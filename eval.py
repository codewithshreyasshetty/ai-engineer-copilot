"""Grounded-answer eval: answerable vs unanswerable questions."""
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
cases=[("What does hybrid search combine?",True),("What do guardrails block?",True),
("How does retrieval augmented generation cite sources?",True),
("What is the stock price of zebra unicorn?",False),("Who won the Mars football cup?",False),
("What is the recipe for moon cheese soup?",False)]
ok=0
for q,exp in cases:
 d=c.post("/chat",json={"question":q}).json(); passed=d["grounded"]==exp; ok+=passed
 print(("PASS" if passed else "FAIL"),q,"-> grounded",d["grounded"])
print(f"EVAL {ok}/{len(cases)}")
