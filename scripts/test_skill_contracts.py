"""Execute documented local setup and JSON examples without making API calls."""
import json
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
IMA = REPO / 'skills' / 'ima-skill'


@unittest.skipUnless(shutil.which('node') and shutil.which('bash'), 'Node and Bash required for documented examples')
class ImaExamplesTests(unittest.TestCase):
    def bash(self, snippet, cwd, env):
        result = subprocess.run(['bash', '-eu', '-c', snippet], cwd=cwd, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def setup_snippet(self, document):
        match = re.search(r'```bash\n(IMA_SKILL_DIR=.*?)\n```', document, re.S)
        self.assertIsNotNone(match)
        return match[1]

    def test_all_module_wrappers_resolve_custom_and_default_codex_home(self):
        for doc in ('SKILL.md', 'knowledge-base/guide.md', 'notes/guide.md'):
            snippet = self.setup_snippet((IMA / doc).read_text(encoding='utf-8'))
            for custom in (False, True):
                with self.subTest(doc=doc, custom=custom), tempfile.TemporaryDirectory() as temporary:
                    root = Path(temporary)
                    home = root / 'user home'
                    codex_home = root / 'custom codex' if custom else home / '.codex'
                    installed = codex_home / 'skills' / 'ima-skill'
                    installed.mkdir(parents=True)
                    # A fake executable records arguments only. No credentials/network.
                    (installed / 'ima_api.cjs').write_text('process.stdout.write(JSON.stringify(process.argv.slice(2)));', encoding='utf-8')
                    env = {**os.environ, 'HOME': str(home)}
                    env.pop('CODEX_HOME', None)
                    if custom:
                        env['CODEX_HOME'] = str(codex_home)
                    output = self.bash(snippet + '\nima_api "openapi/test" \'{"name":"a\\"b"}\'', root, env)
                    self.assertEqual(json.loads(output), ['openapi/test', '{"name":"a\\"b"}'])

    def test_custom_home_preflight_runs_outside_the_skill_directory(self):
        document = (IMA / 'knowledge-base/guide.md').read_text(encoding='utf-8')
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            codex_home = root / 'custom codex'
            installed = codex_home / 'skills' / 'ima-skill'
            shutil.copytree(IMA, installed)
            sample = root / '报价 "sample".pdf'
            sample.write_bytes(b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n')
            env = {**os.environ, 'CODEX_HOME': str(codex_home), 'SAMPLE_FILE': str(sample)}
            output = self.bash(self.setup_snippet(document) + '\nnode "$IMA_SKILL_DIR/knowledge-base/scripts/preflight-check.cjs" --file "$SAMPLE_FILE"', root, env)
            result = json.loads(output)
            self.assertTrue(result['pass'], result)
            self.assertEqual(result['file_name'], sample.name)

    def test_upload_json_builders_preserve_filename_and_dynamic_fields(self):
        document = (IMA / 'knowledge-base/guide.md').read_text(encoding='utf-8')
        builders = {}
        for name in ('REPEATED_BODY', 'CREATE_MEDIA_BODY', 'ADD_KNOWLEDGE_BODY'):
            match = re.search(r'^' + name + r'=\$\(node -e .*?^\' -- .*?\)$', document, re.M | re.S)
            self.assertIsNotNone(match, name)
            builders[name] = match[0]
        for filename in ('simple.pdf', 'a"b\\c\n中文.pdf', '--check.pdf', "$(touch SHOULD_NOT_EXIST)'quoted.pdf"):
            with self.subTest(filename=filename), tempfile.TemporaryDirectory() as temporary:
                env = {**os.environ, 'FILE_NAME': filename, 'MEDIA_TYPE': '1', 'FILE_SIZE': '1234',
                       'CONTENT_TYPE': 'application/pdf', 'FILE_EXT': 'pdf', 'KB_ID': 'kb"\\key',
                       'MEDIA_ID': 'media"\\id', 'COS_KEY': 'cos"\\object'}
                values = {name: json.loads(self.bash(code + '\nprintf \'%s\' "$' + name + '"', temporary, env)) for name, code in builders.items()}
                self.assertEqual(values['REPEATED_BODY']['params'], [{'name': filename, 'media_type': 1}])
                self.assertEqual(values['CREATE_MEDIA_BODY']['file_name'], filename)
                self.assertEqual(values['CREATE_MEDIA_BODY']['file_size'], 1234)
                self.assertEqual(values['ADD_KNOWLEDGE_BODY']['title'], filename)
                self.assertEqual(values['ADD_KNOWLEDGE_BODY']['file_info']['file_name'], filename)
                self.assertEqual(values['ADD_KNOWLEDGE_BODY']['file_info']['cos_key'], env['COS_KEY'])
                self.assertEqual(values['ADD_KNOWLEDGE_BODY']['media_id'], env['MEDIA_ID'])
                for body in values.values():
                    self.assertEqual(body['knowledge_base_id'], env['KB_ID'])
                self.assertFalse((Path(temporary) / 'SHOULD_NOT_EXIST').exists())

    def test_upload_grant_is_read_from_stdin_only(self):
        script = IMA / 'knowledge-base/scripts/cos-upload.cjs'
        grant = {'secret_id': 'temporary-id', 'secret_key': 'temporary-key', 'token': 'test-token',
                 'bucket_name': 'example-123', 'region': 'ap-test', 'cos_key': 'file.pdf'}
        response = {'code': 0, 'data': {'media_id': 'media-1', 'cos_credential': grant}}
        with tempfile.TemporaryDirectory() as directory:
            stub = Path(directory) / 'offline.cjs'
            stub.write_text("""
const { EventEmitter } = require('node:events');
const assert = require('node:assert/strict');
require('node:https').request = (options, callback) => {
  assert.equal(options.headers['x-cos-security-token'], 'test-token');
  assert.ok(!process.argv.includes('test-token'));
  const req = new EventEmitter();
  req.write = () => {};
  req.end = () => {
    const res = new EventEmitter();
    res.statusCode = 200;
    res.resume = () => {};
    callback(res);
    res.emit('end');
  };
  return req;
};
""", encoding='utf-8')
            command = ['node', '-r', str(stub), str(script), '--file', str(stub), '--content-type', 'text/plain']
            for body, extra, success in [(json.dumps(response), [], True), ('bad-json', [], False),
                                         ('{"code":1}', [], False), (json.dumps(response), ['--token', 'test-token'], False)]:
                result = subprocess.run(command + extra, input=body, text=True, capture_output=True)
                self.assertEqual(result.returncode == 0, success, result.stderr)
                for field in ('secret_id', 'secret_key', 'token'):
                    self.assertNotIn(grant[field], result.stdout + result.stderr)
                if success:
                    self.assertEqual(json.loads(result.stdout), {'media_id': 'media-1', 'cos_key': 'file.pdf'})

    def test_api_rejects_credentials_in_argv(self):
        result = subprocess.run(['node', str(IMA / 'ima_api.cjs'), 'openapi/test', '{}',
                                 '{"apiKey":"test-value"}'], text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('命令行', result.stderr)
        self.assertNotIn('test-value', result.stderr + result.stdout)

    def test_only_the_root_is_a_discoverable_skill(self):
        self.assertEqual(list(IMA.rglob('SKILL.md')), [IMA / 'SKILL.md'])
        for module in ('notes', 'knowledge-base'):
            self.assertTrue((IMA / module / 'guide.md').is_file())
            self.assertIn(f'{module}/guide.md', (IMA / 'SKILL.md').read_text(encoding='utf-8'))

    def test_no_stale_claude_install_paths_remain(self):
        for doc in IMA.rglob('*.md'):
            self.assertNotIn('.claude/skills/ima-skill', doc.read_text(encoding='utf-8'), str(doc))


class MattLinksTests(unittest.TestCase):
    def test_only_repairs_missing_official_targets(self):
        spec = importlib.util.spec_from_file_location('repair_matt_links', REPO / 'scripts/repair_matt_links.py')
        repair = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(repair)
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            cache = home / 'cache'
            root = cache / '2'
            manifest = root / '.claude-plugin/plugin.json'
            manifest.parent.mkdir(parents=True)
            names = ['code-review', 'ask-matt', 'custom', 'valid', 'absent', 'ordinary']
            manifest.write_text(json.dumps({'name': 'mattpocock-skills', 'version': '2',
                                            'skills': ['skills/' + name for name in names]}))
            for name in names:
                folder = root / 'skills' / name
                folder.mkdir(parents=True)
                (folder / 'SKILL.md').touch()
            for host in ('.cursor', '.agents'):
                links = home / host / 'skills'
                links.mkdir(parents=True)
                (links / 'ordinary').mkdir()
                (links / 'valid').symlink_to(root / 'skills/valid')
                (links / 'custom').symlink_to(home / 'other/custom')
                for name in ['ask-matt', 'code-review']:
                    (links / name).symlink_to(cache / '1/skills' / name)
            planned = list(repair.repairs(home, cache))
            self.assertEqual({link for link, _ in planned},
                             {home / host / 'skills/code-review' for host in ('.cursor', '.agents')})
            self.assertTrue(all(target == root / 'skills/code-review' for _, target in planned))


class GuidanceTests(unittest.TestCase):
    def test_discovered_processes_require_verified_ownership_or_confirmation(self):
        document = (REPO / 'skills/stabilize-local-agent-project/SKILL.md').read_text(encoding='utf-8')
        self.assertNotIn('立即停止它', document)
        for boundary in ('当前 Agent 在本轮任务中启动', '身份已核实且可安全中止', '获得用户明确确认后再停止', '等待确认期间不得终止、暂停或重启'):
            self.assertIn(boundary, document)



if __name__ == '__main__':
    unittest.main()
