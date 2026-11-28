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
  return { token: access_token, issuedAt: Date.now(), lifetimeMs: expires_in * 1000 };
}

export function initialAuth() {
  return __ENV.TOKEN ? { token: __ENV.TOKEN } : passwordGrant();
}

// k6 gives each virtual user its own module state. Renew credentials before
// expiry, including during long ingest polling loops.
let current;
function scheduleRenewal(auth) {
  // setup() shares the first token across VUs. Give each VU its own
  // renewal time so password grants do not arrive in a single burst.
  const renewAt = auth.lifetimeMs
    ? auth.issuedAt + auth.lifetimeMs * (0.65 + 0.25 * Math.random())
    : Infinity;
  return { token: auth.token, renewAt };
}

export function bearer(initial) {
  if (!current) current = scheduleRenewal(initial);
  if (Date.now() >= current.renewAt) {
    current = scheduleRenewal(passwordGrant());
  }
  return `Bearer ${current.token}`;
}
