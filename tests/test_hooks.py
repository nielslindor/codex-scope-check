import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOOKS = json.loads((ROOT / 'hooks/hooks.json').read_text())['hooks']


class HookTests(unittest.TestCase):
    def run_hook(self, event, **payload):
        payload['hook_event_name'] = event
        with tempfile.TemporaryDirectory() as home:
            Path(home, 'AGENTS.md').write_text('Synthetic turn instructions.')
            env = dict(os.environ, CODEX_HOME=home, PLUGIN_ROOT=str(ROOT))
            result = subprocess.run(
                HOOKS[event][0]['hooks'][0]['command'], shell=True, env=env,
                input=json.dumps(payload), capture_output=True, text=True, check=True,
            )
        return json.loads(result.stdout)

    def test_turn_reads_active_home(self):
        context = self.run_hook('UserPromptSubmit')['hookSpecificOutput']
        self.assertEqual(context['hookEventName'], 'UserPromptSubmit')
        self.assertIn('Synthetic turn instructions.', context['additionalContext'])

    def test_stop(self):
        complete = 'Outcome: complete\nEvidence: verified\nDrift: none'
        drift = complete.replace('Drift: none', 'Drift: changed method') + '\nReason: dependency unavailable\nBasis: observed error'
        passed = drift + '\nScope verdict: in scope\nScope evidence: reviewer traced the change to the request'
        blocked = drift.replace('Outcome: complete', 'Outcome: blocked') + '\nScope verdict: unverified\nScope evidence: reviewer unavailable\nRemaining: check change\nBlocker: reviewer access'
        for reply, repeated, allow in [
            (complete, False, True), (complete + '\nRemaining: deploy', True, False),
            ('I can finish later.', True, False), (drift, True, False),
            (passed, False, False), (passed, True, True),
            (passed.replace('in scope', 'out of scope'), True, False),
            (blocked, True, True),
        ]:
            with self.subTest(reply=reply, repeated=repeated):
                result = self.run_hook('Stop', last_assistant_message=reply, stop_hook_active=repeated)
                self.assertEqual(result == {}, allow)
