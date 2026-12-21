import math,re
from collections import Counter,defaultdict
TOKEN=re.compile(r"[a-z0-9]+")
STOP=set("the a an and or of to in is are was were for on with as by at from this that it be".split())
def tokens(t): return [x for x in TOKEN.findall(t.lower()) if x not in STOP and len(x)>1]
def chunk_text(text,size=600,overlap=100):
 text=" ".join(text.split()); out=[]; i=0
 while i<len(text):
  out.append(text[i:i+size])
  if i+size>=len(text): break
  i+=size-overlap
 return [c for c in out if c.strip()]
class Index:
 def __init__(self): self.chunks=[]  # dict doc,page,text,tf
 def add(self,doc,pages):
  n=0
  for page,text in pages:
   for c in chunk_text(text):
    self.chunks.append({"id":len(self.chunks),"doc":doc,"page":page,"text":c,"tf":Counter(tokens(c))}); n+=1
  return n
 def search(self,q,k=4):
  qt=tokens(q)
  if not qt or not self.chunks: return []
  N=len(self.chunks); df=Counter()
  for c in self.chunks:
   for t in set(c["tf"]): df[t]+=1
  avg=sum(sum(c["tf"].values()) for c in self.chunks)/N
  scored=[]
  for c in self.chunks:
   dl=sum(c["tf"].values()) or 1; s=0.0
   for t in qt:
    if t not in c["tf"]: continue
    idf=math.log(1+(N-df[t]+0.5)/(df[t]+0.5)); f=c["tf"][t]
    s+=idf*f*2.2/(f+1.2*(0.25+0.75*dl/avg))  # BM25
   if s>0: scored.append((s,c))
  scored.sort(key=lambda x:-x[0])
  return [{"score":round(s,4),"doc":c["doc"],"page":c["page"],"chunk_id":c["id"],"text":c["text"]} for s,c in scored[:k]]
