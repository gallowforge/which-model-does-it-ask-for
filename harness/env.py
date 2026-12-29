"""env.py   the settings of a run: dummy keys, every base URL on the recorder. Taken over from the pilot's measure.py."""
import os, re
NAMES = re.compile(r'\b(gpt-\d[\w.\-]*|o[1345](?:-[\w\-]+)?(?=[\s\'"`,.;:)]|$)|claude-[\w.\-]+|gemini-\d[\w.\-]*|text-embedding-[\w\-]+|tts-1[\w\-]*|whisper-1|dall-e-\d|command-[ar][\w\-]*|(?:open-)?(?:mistral|codestral)-[\w\-]+)')


def environment(port, extra):
    u = 'http://127.0.0.1:%d' % port
    e = {
        'PATH': '/lab/env/bin:/usr/bin', 'HOME': os.environ.get('HOME', '/home/u'), 'LANG': 'C.UTF-8', 'TMPDIR': '/tmp',
        'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUNBUFFERED': '1', 'PROBE_BASE': u, 'PROBE_BASE_V1': u + '/v1',
        # dummy keys only
        'OPENAI_API_KEY': 'sk-test', 'ANTHROPIC_API_KEY': 'sk-ant-test', 'GOOGLE_API_KEY': 'test-key', 'GEMINI_API_KEY': 'test-key',
        'CO_API_KEY': 'test-key', 'COHERE_API_KEY': 'test-key', 'MISTRAL_API_KEY': 'test-key',
        # the base URL settings the provider SDKs read
        'OPENAI_BASE_URL': u + '/v1', 'OPENAI_API_BASE': u + '/v1', 'ANTHROPIC_BASE_URL': u, 'ANTHROPIC_API_BASE': u,
        'GOOGLE_GEMINI_BASE_URL': u, 'GEMINI_API_BASE': u, 'CO_API_URL': u, 'COHERE_API_BASE': u, 'MISTRAL_API_BASE': u,
        # a request for any other host comes to the recorder as a proxy request and is refused there
        'HTTP_PROXY': u, 'HTTPS_PROXY': u, 'ALL_PROXY': u, 'http_proxy': u, 'https_proxy': u, 'all_proxy': u,
        'NO_PROXY': '127.0.0.1,localhost', 'no_proxy': '127.0.0.1,localhost',
        # no telemetry, no update checks
        'NODE_USE_ENV_PROXY': '1', 'DO_NOT_TRACK': '1', 'ANONYMIZED_TELEMETRY': 'false', 'LITELLM_MODEL_COST_MAP_URL': u + '/litellm-map.json', 'TIKTOKEN_CACHE_DIR': '/lab/harness/static/tiktoken', 'HF_HUB_OFFLINE': '1',
        'LANGCHAIN_TRACING_V2': 'false', 'OTEL_SDK_DISABLED': 'true', 'CREWAI_DISABLE_TELEMETRY': 'true', 'MEM0_TELEMETRY': 'false',
    }
    e.update(extra)
    return e
