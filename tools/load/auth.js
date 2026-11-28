import http from 'k6/http';

function passwordGrant() {
  const url = (__ENV.KC_URL || 'http://localhost:8081').replace(/\/+$/, '');
  const realm = __ENV.KC_REALM || 'asker';
  const response = http.post(`${url}/realms/${realm}/protocol/openid-connect/token`, {
    client_id: __ENV.KC_CLIENT || 'asker-web',
    grant_type: 'password',
    username: __ENV.KC_USER || 'alice',
    password: __ENV.KC_PASS || 'password123',
  });
  if (response.status !== 200) {
    throw new Error(`Keycloak password grant failed with HTTP ${response.status}`);
  }
  const { access_token, expires_in } = response.json();
  if (!access_token || !(expires_in > 0)) {
    throw new Error('Keycloak returned an incomplete access token response');
  }
  return { token: access_token, renewAt: Date.now() + expires_in * 900 };
}

export function initialAuth() {
  return __ENV.TOKEN ? { token: __ENV.TOKEN } : passwordGrant();
}

// k6 gives each virtual user its own module state. Renew credentials before
// expiry, including during long ingest polling loops.
let current;
export function bearer(initial) {
  current = current || initial;
  if (current.renewAt && Date.now() >= current.renewAt) {
    current = passwordGrant();
  }
  return `Bearer ${current.token}`;
}
