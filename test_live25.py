import unittest
from types import SimpleNamespace
from unittest.mock import patch
from arena25 import prepare
from qwen25 import next_move

class PublicDemo(unittest.TestCase):
    def test_inputs(self):
        d=dict(formula='P -> Q || P',domain='Nat',agents=['focus','dfs','qwen'])
        self.assertTrue(prepare(d)[0]['head'].endswith('P → Q ∨ P'))
        for key,value in [('formula','by sorry'),('formula','P; #eval'),('agents',['training']),('agents',['qwen','qwen'])]:
            with self.assertRaises(ValueError):prepare({**d,key:value})

    def test_sampling_boundary(self):
        env=SimpleNamespace(stack=[dict(goals=[dict(vars=[])],state='⊢ P',errors=[['left','lean_error','hidden diagnostic']],withdrawn=[])],
            task={'head':'theorem showcase_goal (P : Prop) : P'},remaining=4,config=SimpleNamespace(budget=6),can_back=True,path=[],events=[])
        for raw,expected in [('by assumption','assumption'),('BACK','BACK'),('sorry','未支持的动作'),('secret model output','未支持的动作')]:
            with patch('qwen25.sample',return_value=raw) as sampler:
                self.assertEqual(next_move(env,lambda **kw:None),expected)
                self.assertNotIn('hidden diagnostic',sampler.call_args.args[0])
    @patch("qwen25.configured",return_value=True)
    def test_sampler_after_warmup(self,configured):
        import qwen25,sys
        from unittest.mock import MagicMock
        sdk=MagicMock()
        tok=MagicMock()
        tok.decode.return_value='ring'
        sampler=MagicMock()
        with patch.dict(sys.modules,{'pytrio':sdk}),patch.object(qwen25,'client',(None,sampler,tok)),patch.object(qwen25,'state'),patch.object(qwen25,'last_ok'):
            self.assertEqual(qwen25.sample('test'),'ring')
            self.assertEqual(qwen25.status(),'ok')
            sampler.sample.side_effect=TimeoutError()
            with self.assertRaises(TimeoutError):qwen25.sample('test')
            self.assertIsNone(qwen25.client)
            self.assertEqual(qwen25.status(),'error')

if __name__=='__main__':unittest.main()
