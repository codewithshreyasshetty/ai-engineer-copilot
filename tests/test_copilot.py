import io,unittest
from fastapi.testclient import TestClient
from app.main import app,index
from app.tools import calc,Registry
c=TestClient(app)
class T(unittest.TestCase):
 def test_health(self): self.assertEqual(c.get("/health").json()["status"],"ok")
 def test_chat_grounded_citations(self):
  d=c.post("/chat",json={"question":"What does hybrid search combine?"}).json()
  self.assertTrue(d["grounded"]); self.assertTrue(d["citations"]); self.assertIn("BM25",d["answer"])
 def test_chat_refusal(self):
  d=c.post("/chat",json={"question":"What is the capital of Mars colony zebra?"}).json()
  self.assertFalse(d["grounded"]); self.assertEqual(d["citations"],[])
 def test_ingest_text_then_chat(self):
  r=c.post("/ingest",files={"file":("notes.txt",io.BytesIO(b"Photosynthesis converts sunlight water and carbon dioxide into oxygen and glucose in plants."),"text/plain")})
  self.assertEqual(r.status_code,200); self.assertGreaterEqual(r.json()["chunks_added"],1)
  d=c.post("/chat",json={"question":"What does photosynthesis convert sunlight into?"}).json(); self.assertTrue(d["grounded"])
 def test_ingest_rejects_type(self):
  r=c.post("/ingest",files={"file":("x.exe",io.BytesIO(b"hi"),"application/octet-stream")}); self.assertEqual(r.status_code,415)
 def test_ingest_pdf(self):
  from pypdf import PdfWriter
  w=PdfWriter(); w.add_blank_page(200,200); b=io.BytesIO(); w.write(b)
  r=c.post("/ingest",files={"file":("blank.pdf",io.BytesIO(b.getvalue()),"application/pdf")})
  self.assertEqual(r.status_code,422)  # no extractable text, handled gracefully
 def test_calc_safe(self):
  self.assertEqual(calc("12*(3+4)"),84)
  with self.assertRaises(Exception): calc("__import__('os')")
 def test_agent_scope_and_approval(self):
  self.assertFalse(c.post("/agent/run",json={"tool":"calculator","arguments":{"expression":"1+1"},"scopes":[]}).json()["ok"])
  d=c.post("/agent/run",json={"tool":"send_email","arguments":{"to":"a@b.c"},"scopes":["write:email"]}).json()
  self.assertTrue(d.get("needs_approval"))
 def test_agent_doc_search(self):
  d=c.post("/agent/run",json={"tool":"doc_search","arguments":{"query":"guardrails prompt injection"},"scopes":["read:docs"]}).json()
  self.assertTrue(d["ok"]); self.assertTrue(d["result"])
 def test_validation(self): self.assertEqual(c.post("/chat",json={"question":""}).status_code,422)
if __name__=="__main__": unittest.main()
