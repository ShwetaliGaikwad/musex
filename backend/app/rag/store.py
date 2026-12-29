"""Document store with chunking + TF-IDF retrieval and citations.
Interface mirrors a vector store (add/search) so Qdrant can replace the
local implementation in production without touching the agent."""
import sqlite3, os, re, math, collections
DB=os.getenv("MUSEX_DB","musex.db")
def _db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY,doc TEXT,idx INTEGER,text TEXT)")
    return c
def _tokens(s): return re.findall(r"[a-z0-9]+",s.lower())
def add_document(name:str,text:str,chunk_chars:int=600)->int:
    chunks=[text[i:i+chunk_chars] for i in range(0,len(text),chunk_chars)] or [text]
    c=_db(); c.execute("DELETE FROM chunks WHERE doc=?",(name,))
    c.executemany("INSERT INTO chunks(doc,idx,text) VALUES(?,?,?)",[(name,i,ch) for i,ch in enumerate(chunks)])
    c.commit(); c.close(); return len(chunks)
def search(query:str,k:int=3)->list:
    c=_db(); rows=c.execute("SELECT doc,idx,text FROM chunks").fetchall(); c.close()
    if not rows: return []
    docs=[_tokens(r["text"]) for r in rows]; q=set(_tokens(query))
    df=collections.Counter(t for d in docs for t in set(d)); n=len(docs)
    scored=[]
    for r,d in zip(rows,docs):
        tf=collections.Counter(d); score=sum(tf[t]*(math.log((n+1)/(df[t]+1))+1) for t in q if t in tf)
        if score>0: scored.append((score,r))
    scored.sort(key=lambda x:-x[0])
    return [{"doc":r["doc"],"chunk":r["idx"],"text":r["text"][:300],"score":round(s,2)} for s,r in scored[:k]]
def list_documents()->list:
    c=_db(); rows=c.execute("SELECT doc,COUNT(*) n FROM chunks GROUP BY doc").fetchall(); c.close()
    return [{"doc":r["doc"],"chunks":r["n"]} for r in rows]
