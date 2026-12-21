import ast,operator,re
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Mod:operator.mod,ast.Pow:operator.pow,ast.USub:operator.neg}
def calc(expr):
 if len(expr)>200: raise ValueError("expression too long")
 def ev(n):
  if isinstance(n,ast.Expression): return ev(n.body)
  if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)): return n.value
  if isinstance(n,ast.BinOp) and type(n.op) in OPS:
   if isinstance(n.op,ast.Pow) and abs(ev(n.right))>6: raise ValueError("exponent too large")
   return OPS[type(n.op)](ev(n.left),ev(n.right))
  if isinstance(n,ast.UnaryOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.operand))
  raise ValueError("only arithmetic allowed")
 return ev(ast.parse(expr,mode="eval"))
def summarize(text,max_sent=3):
 s=[x.strip() for x in re.split(r"(?<=[.!?])\s+",text) if x.strip()]
 return " ".join(s[:max_sent])
class Tool:
 def __init__(self,name,desc,scope,risk,fn): self.name,self.desc,self.scope,self.risk,self.fn=name,desc,scope,risk,fn
class Registry:
 def __init__(self,index):
  self.tools={
   "calculator":Tool("calculator","Safe arithmetic","compute","low",lambda a:calc(a["expression"])),
   "doc_search":Tool("doc_search","Search ingested docs with citations","read:docs","low",lambda a:index.search(a["query"],int(a.get("k",4)))),
   "summarize":Tool("summarize","Extractive summary","read:docs","low",lambda a:summarize(a["text"])),
   "send_email":Tool("send_email","Simulated email (never sends)","write:email","high",lambda a:{"simulated":True,"to":a.get("to")}),
  }
 def list(self): return [{"name":t.name,"description":t.desc,"scope":t.scope,"risk":t.risk} for t in self.tools.values()]
 def run(self,name,args,scopes,approve=False):
  t=self.tools.get(name)
  if not t: return {"ok":False,"error":"unknown tool"}
  if t.scope not in scopes: return {"ok":False,"error":f"missing scope {t.scope}"}
  if t.risk=="high" and not approve: return {"ok":False,"error":"human approval required","needs_approval":True}
  try: return {"ok":True,"tool":name,"result":t.fn(args or {})}
  except Exception as e: return {"ok":False,"error":str(e)}
