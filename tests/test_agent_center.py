import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from finagent.services.monitoring import active,record
from finagent.ui.agent_ui import history
from finagent.processing.engine import analyze_v3
class AgentCenterTests(unittest.TestCase):
 def test_link(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'db';record(p,'same.pdf','ok',[],1,1);record(p,'same.pdf','ok',[],2,2)
   self.assertEqual(len(history(p,1)),1);self.assertEqual(len(history(p)),2)
 def test_llm(self):
  for enabled,status in [(False,'skipped'),(True,'error')]:
   trace=[];token=active.set(trace)
   try:
    with patch('finagent.processing.engine.llm_agent',side_effect=RuntimeError('offline')):analyze_v3('a.txt',b'hello','hello',enabled)
   finally:active.reset(token)
   self.assertEqual([s['status'] for s in trace if s['stage']=='LLM'],[status])
