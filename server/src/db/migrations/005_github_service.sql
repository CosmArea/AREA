-- GitHub, the first service a user connects with OAuth2. Its tokens go in subscriptions.
INSERT INTO services (slug, name) VALUES ('github', 'GitHub') ON CONFLICT (slug) DO NOTHING;
