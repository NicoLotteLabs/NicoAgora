import time
import unittest
from unittest.mock import patch
import debate_core as c

class DebateTests(unittest.TestCase):
    def req(self, **kw):
        return c.request('Sujet public', 'debate', [], time.time()+60, **kw)
    def test_request(self):
        r=self.req(contradiction=75)
        self.assertTrue(c.valid(r))
        self.assertFalse(c.valid(dict(r,contradiction=101)))
        self.assertFalse(c.valid(dict(r,deadline=time.time()-1)))
    def test_openings(self):
        for text in ("Je suis d'accord.", "Je d'accord", "Tu as raison", "Effectivement", "Daisy : Absolument !"):
            self.assertTrue(c.automatic_opening(text),text)
        self.assertFalse(c.automatic_opening('Une hypothese requiert des preuves.'))
    def test_profiles(self):
        self.assertNotEqual(c.debate_instruction('Daisy','debate',90),c.debate_instruction('Catherine','debate',90))
        self.assertNotEqual(c.debate_instruction('Daisy','debate',0),c.debate_instruction('Daisy','debate',100))
    def test_repeat(self):
        self.assertTrue(c.repeated('Un argument doit etre verifiable.','Un argument doit etre verifiable.'))
        self.assertFalse(c.repeated('Une hypothese est testable.','Les valeurs sont subjectives.'))
    def test_retry(self):
        with patch.object(c,'_generate',side_effect=[{'speaker':'Catherine','text':"Je suis d'accord.",'seconds':1},{'speaker':'Catherine','text':'Une hypothese exige des preuves.','seconds':1}]) as g:
            a=c.generate(self.req(),'Catherine','qwen3:1.7b')
            self.assertTrue(a['revised'])
            self.assertEqual(g.call_count,2)
    def test_retry_limit(self):
        with patch.object(c,'_generate',return_value={'speaker':'Catherine','text':"Je suis d'accord.",'seconds':1}) as g:
            a=c.generate(self.req(),'Catherine','qwen3:1.7b')
            self.assertTrue(a['repetition_detected'])
            self.assertEqual(g.call_count,2)
    def test_private(self):
        self.assertFalse(c.valid(dict(self.req(),topic='Mon mot de passe est confidentiel')))
if __name__=='__main__':unittest.main()
