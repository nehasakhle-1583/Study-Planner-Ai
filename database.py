import os
from urllib.parse import urlsplit
from dotenv import load_dotenv
from supabase import create_client

load_dotenv(override=True)


def get_supabase(token=None):
    raw = os.getenv('SUPABASE_URL', '').strip().rstrip('/')
    key = os.getenv('SUPABASE_KEY', '').strip()
    parsed = urlsplit(raw)
    if parsed.scheme != 'https' or not parsed.hostname or not parsed.hostname.endswith('.supabase.co') or not key or key == 'your_publishable_key':
        raise ValueError('Set the Supabase project URL and publishable key in .env.')
    if parsed.path not in ('', '/rest/v1', '/auth/v1') or parsed.query or parsed.fragment:
        raise ValueError('Use the base Supabase project URL, without an API path.')
    url = f'https://{parsed.hostname}'
    client = create_client(url, key)
    if token:
        client.postgrest.auth(token)
    return client


if __name__ == '__main__':
    client = get_supabase()
    print('Supabase client initialized')
    print('Testing guest authentication...')
    result = client.auth.sign_in_anonymously()
    print('Authentication successful:', bool(result.session))
    if result.session:
        client.postgrest.auth(result.session.access_token)
        for table in ('study_plans', 'saved_study_plans', 'study_progress'):
            client.table(table).select('id').limit(1).execute()
            print(table + ': read successful')
