import io,os,re,time
from collections import defaultdict,deque
from fastapi import FastAPI,UploadFile,File,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse
from pydantic import BaseModel,Field
from .retrieval import Index,tokens
from .tools import Registry
app=FastAPI(title="AI Engineer Copilot",version="1.0.0",description="Chat with PDFs (RAG) + MCP-style agent tools + FastAPI chatbot API. Answers only from ingested docs, with citations.")
index=Index(); registry=Registry(index)
MAX_BYTES=int(os.getenv("MAX_UPLOAD_BYTES","5000000")); RATE=int(os.getenv("RATE_LIMIT_PER_MIN","60"))
hits=defaultdict(deque)
@app.middleware("http")
async def guard(request:Request,call_next):
 now=time.time(); q=hits[request.client.host if request.client else "?"]
 while q and q[0]<now-60: q.popleft()
 if len(q)>=RATE: return JSONResponse({"detail":"rate limit exceeded"},status_code=429)
 q.append(now); resp=await call_next(request)
 resp.headers["X-Content-Type-Options"]="nosniff"; resp.headers["X-Frame-Options"]="DENY"
 return resp
# seed demo doc so UI/chat works out of the box
index.add("demo-handbook.txt",[(1,"Retrieval augmented generation grounds answers in retrieved document chunks and cites sources. Hybrid search combines BM25 keyword matching with vector search to improve recall. Guardrails block prompt injection, mask secrets, and require human approval for risky tools. FastAPI provides automatic OpenAPI docs at /docs and request validation with Pydantic.")])
class ChatIn(BaseModel): question:str=Field(min_length=1,max_length=2000)
class AgentIn(BaseModel):
 tool:str; arguments:dict={}; scopes:list[str]=[]; approve:bool=False
@app.get("/health")
def health(): return {"status":"ok","chunks":len(index.chunks),"tools":[t["name"] for t in registry.list()]}
@app.get("/tools")
def tools(): return {"tools":registry.list()}
@app.post("/ingest")
async def ingest(file:UploadFile=File(...)):
 data=await file.read(MAX_BYTES+1)
 if len(data)>MAX_BYTES: raise HTTPException(413,"file too large")
 name=file.filename or "upload"
 if name.lower().endswith(".pdf"):
  try:
   from pypdf import PdfReader
   reader=PdfReader(io.BytesIO(data)); pages=[(i+1,p.extract_text() or "") for i,p in enumerate(reader.pages)]
  except Exception: raise HTTPException(422,"could not parse PDF")
 elif name.lower().endswith((".txt",".md")):
  try: pages=[(1,data.decode("utf-8"))]
  except Exception: raise HTTPException(422,"text must be UTF-8")
 else: raise HTTPException(415,"only .pdf, .txt, .md supported")
 if not any(t.strip() for _,t in pages): raise HTTPException(422,"no extractable text (scanned PDF needs OCR)")
 n=index.add(name,pages)
 return {"doc":name,"pages":len(pages),"chunks_added":n,"total_chunks":len(index.chunks)}
@app.post("/chat")
def chat(body:ChatIn):
 hits_=index.search(body.question,4)
 # refusal gate: need meaningful overlap, not just one common word
 q=set(tokens(body.question)); best=hits_[0] if hits_ else None
 overlap=len(q & set(tokens(best["text"]))) if best else 0
 if not best or overlap<2:
  return {"answer":"I don't have enough information in the ingested documents to answer that.","citations":[],"grounded":False}
 # extractive answer: sentences from top chunks containing query terms
 sents=[]
 for h in hits_[:2]:
  for s in re.split(r"(?<=[.!?])\s+",h["text"]):
   if q & set(tokens(s)): sents.append(s.strip())
 answer=" ".join(dict.fromkeys(sents))[:1200] or best["text"][:600]
 cites=[{"doc":h["doc"],"page":h["page"],"chunk_id":h["chunk_id"],"score":h["score"]} for h in hits_]
 return {"answer":answer,"citations":cites,"grounded":True}
@app.post("/agent/run")
def agent(body:AgentIn): return registry.run(body.tool,body.arguments,set(body.scopes),body.approve)
@app.get("/")
def home():
 p=os.path.join(os.path.dirname(__file__),"..","index.html")
 return FileResponse(p) if os.path.exists(p) else {"service":"AI Engineer Copilot","docs":"/docs"}
