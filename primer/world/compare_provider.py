"""Small, bounded API adapter shared by both arms of the adult text comparison.

No retries, raw-response logging, transcript persistence, or microphone capture.
Errors deliberately expose fixed codes only. store=False disables Responses storage;
it is not a claim that the organisation has Zero Data Retention approval.
"""
import json
import time
import urllib.error
import urllib.request


class ProviderError(Exception):
    """Safe error code suitable for the comparison UI; never provider prose."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)


def _object_without_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate_json_key')
        result[key] = value
    return result


def _decode_json(raw):
    return json.loads(raw, object_pairs_hook=_object_without_duplicates,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('invalid_number')))


def _matches_schema(value, schema):
    """Validate the deliberately small JSON-schema subset used by this trial.

    Provider strict output is useful, but malformed or partial replies are still
    rejected here. Semantic provenance/id limits belong to the state controller.
    """
    kind = schema.get('type')
    if kind == 'object':
        if not isinstance(value, dict):
            return False
        properties = schema.get('properties', {})
        if any(key not in value for key in schema.get('required', [])):
            return False
        if schema.get('additionalProperties') is False and set(value) - set(properties):
            return False
        return all(key not in properties or _matches_schema(item, properties[key])
                   for key, item in value.items())
    if kind == 'array':
        return (isinstance(value, list)
                and len(value) >= schema.get('minItems', 0)
                and len(value) <= schema.get('maxItems', 100000)
                and all(_matches_schema(item, schema['items']) for item in value))
    if kind == 'string':
        return (isinstance(value, str)
                and len(value) >= schema.get('minLength', 0)
                and len(value) <= schema.get('maxLength', 1000000)
                and ('enum' not in schema or value in schema['enum']))
    if kind == 'boolean':
        return isinstance(value, bool)
    if kind == 'integer':
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == 'null':
        return value is None
    return False


def _safe_usage(usage):
    """Return numerical accounting only, including reasoning/cache if supplied."""
    if not isinstance(usage, dict):
        return {}
    result = {}
    for key in ('input_tokens', 'output_tokens', 'total_tokens'):
        value = usage.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            result[key] = value
    for key, counter in (('input_tokens_details', 'cached_tokens'),
                         ('output_tokens_details', 'reasoning_tokens')):
        details = usage.get(key)
        value = details.get(counter) if isinstance(details, dict) else None
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            result[key] = {counter: value}
    return result


class Provider:
    RESPONSE_LIMIT = 2 * 1024 * 1024
    AUDIO_LIMIT = 2 * 1024 * 1024

    def __init__(self, key, model='gpt-5.4'):
        # Saved comparisons remain inspectable without an API key. Only a paid
        # request requires credentials, checked before any network operation.
        if not isinstance(key, str):
            raise ProviderError('provider_key_missing')
        if not isinstance(model, str) or not model.strip() or len(model) > 128:
            raise ProviderError('provider_model_invalid')
        self.key = key.strip()
        self.model = model

    def _post(self, path, payload, limit):
        if not self.key:
            raise ProviderError('provider_key_missing')
        started = time.monotonic()
        try:
            request = urllib.request.Request(
                'https://api.openai.com/v1/' + path,
                data=json.dumps(payload, ensure_ascii=False, allow_nan=False).encode('utf-8'),
                headers={'Authorization': 'Bearer ' + self.key,
                         'Content-Type': 'application/json'}, method='POST')
            with urllib.request.urlopen(request, timeout=90) as response:
                raw = response.read(limit + 1)
            if not isinstance(raw, bytes):
                raise ProviderError('provider_malformed_response')
            if len(raw) > limit:
                raise ProviderError('provider_response_limit')
            return raw, max(0, round((time.monotonic() - started) * 1000))
        except ProviderError:
            raise
        except urllib.error.HTTPError as exc:
            # Do not read the body: it may echo input, authentication or service details.
            if exc.code in (401, 403):
                code = 'provider_auth_failed'
            elif exc.code == 429:
                code = 'provider_rate_limited'
            else:
                code = 'provider_request_failed'
            raise ProviderError(code) from None
        except (TimeoutError, urllib.error.URLError):
            raise ProviderError('provider_connection_failed') from None
        except Exception:
            raise ProviderError('provider_request_failed') from None

    def _response(self, instructions, messages, output_format=None):
        payload = {
            'model': self.model, 'store': False, 'instructions': instructions,
            'input': messages, 'reasoning': {'effort': 'medium'},
            'max_output_tokens': 6000,
        }
        if output_format is not None:
            payload['text'] = {'format': output_format}
        raw, elapsed_ms = self._post('responses', payload, self.RESPONSE_LIMIT)
        try:
            response = _decode_json(raw)
            if not isinstance(response, dict):
                raise ProviderError('provider_malformed_response')
            if response.get('status') != 'completed':
                raise ProviderError('provider_incomplete')
            output = response.get('output')
            if not isinstance(output, list):
                raise ProviderError('provider_malformed_response')
            texts = []
            for item in output:
                if not isinstance(item, dict):
                    raise ProviderError('provider_malformed_response')
                if item.get('type') == 'refusal':
                    raise ProviderError('provider_refused')
                if item.get('type') != 'message':
                    continue
                if item.get('status', 'completed') != 'completed':
                    raise ProviderError('provider_incomplete')
                content = item.get('content')
                if not isinstance(content, list):
                    raise ProviderError('provider_malformed_response')
                for part in content:
                    if not isinstance(part, dict):
                        raise ProviderError('provider_malformed_response')
                    if part.get('type') == 'refusal':
                        raise ProviderError('provider_refused')
                    if part.get('type') == 'output_text':
                        if not isinstance(part.get('text'), str):
                            raise ProviderError('provider_malformed_response')
                        texts.append(part['text'])
            text = ''.join(texts).strip()
            if not text:
                raise ProviderError('provider_empty_response')
            return {'text': text, 'usage': _safe_usage(response.get('usage')),
                    'elapsed_ms': elapsed_ms}
        except ProviderError:
            raise
        except Exception:
            raise ProviderError('provider_malformed_response') from None

    def text(self, instructions, messages):
        """One response to explicit user/assistant text history, with equal settings."""
        if (not isinstance(instructions, str) or not isinstance(messages, list)
                or any(not isinstance(item, dict)
                       or set(item) != {'role', 'content'}
                       or item['role'] not in ('user', 'assistant')
                       or not isinstance(item['content'], str) for item in messages)):
            raise ProviderError('provider_invalid_input')
        return self._response(instructions, messages)

    def structured(self, instructions, payload, schema, schema_name):
        """One schema-validated proposal; validation does not commit any state."""
        if (not isinstance(instructions, str) or not isinstance(schema, dict)
                or not isinstance(schema_name, str) or not schema_name):
            raise ProviderError('provider_invalid_input')
        try:
            input_text = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        except Exception:
            raise ProviderError('provider_invalid_input') from None
        result = self._response(instructions, input_text, {
            'type': 'json_schema', 'name': schema_name, 'strict': True, 'schema': schema,
        })
        try:
            value = _decode_json(result['text'])
            if not _matches_schema(value, schema):
                raise ProviderError('provider_invalid_structure')
        except ProviderError:
            raise
        except Exception:
            raise ProviderError('provider_invalid_structure') from None
        return {'data': value, 'usage': result['usage'], 'elapsed_ms': result['elapsed_ms']}

    def speech(self, text, actor, language):
        """Optional equal-voice playback after both columns are displayed/accepted."""
        if (not isinstance(text, str) or not text.strip()
                or actor not in ('lumi', 'wizard') or language not in ('it', 'en')):
            raise ProviderError('provider_invalid_input')
        locale = 'Italiano naturale.' if language == 'it' else 'Natural English.'
        style = (
            'Speak as Lumi, a fictional child character: light, spontaneous everyday '
            'conversation, genuinely interested in the detail. Simple, unhurried phrasing; '
            'no coach, counsellor or assistant cadence, no baby talk or exaggerated acting.'
            if actor == 'lumi' else
            'Speak as the fictional Mago (Wizard): warm, thoughtful and conversational, '
            'with understated playful dignity. Allow gentle humour to arise from the '
            'words; no booming caricature or theatrical announcement.'
        )
        payload = {
            'model': 'gpt-4o-mini-tts', 'voice': 'marin' if actor == 'lumi' else 'cedar',
            'input': text, 'instructions': locale + ' ' + style,
            'response_format': 'mp3',
        }
        raw, elapsed_ms = self._post('audio/speech', payload, self.AUDIO_LIMIT)
        if not raw:
            raise ProviderError('provider_empty_audio')
        # JSON/HTML responses must never be handed to the browser as an audio file.
        if not (raw.startswith(b'ID3') or (len(raw) >= 2 and raw[0] == 0xff
                                         and raw[1] & 0xe0 == 0xe0)):
            raise ProviderError('provider_invalid_audio')
        return {'audio': raw, 'elapsed_ms': elapsed_ms}
