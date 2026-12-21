import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import axe from 'axe-core';
import { describe, expect, it } from 'vitest';
import { fakeServer, renderApp } from '../test/render';

const dashboard = {
  'GET /runs': { body: { runs: [], last_24h: { success: 0, failed: 0 } } },
  'GET /workflows': { body: [] },
  'GET /services': { body: [] },
};

async function logIn(email: string, password: string) {
  await userEvent.type(screen.getByLabelText(/email/i, { selector: 'input' }), email);
  await userEvent.type(screen.getByLabelText(/password/i, { selector: 'input' }), password);
  await userEvent.click(screen.getByRole('button', { name: 'Log in' }));
}

describe('authentication', () => {
  it('sends a visitor without a token to the login page', () => {
    fakeServer({});
    renderApp('/workflows');
    expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument();
  });

  it('logs in, keeps the token and opens the dashboard', async () => {
    const fetch = fakeServer({
      'POST /auth/login': { body: { access_token: 'jwt', token_type: 'bearer' } },
      ...dashboard,
    });
    renderApp('/login');
    await logIn('ada@example.com', 'correct horse');

    expect(await screen.findByRole('heading', { name: 'Latest runs' })).toBeInTheDocument();
    expect(localStorage.getItem('area.token')).toBe('jwt');
    const [, init] = fetch.mock.calls[0];
    expect(JSON.parse(init.body as string)).toEqual({
      email: 'ada@example.com',
      password: 'correct horse',
    });
  });

  it('logs in right after registering, or asks to confirm when the server wants it', async () => {
    let loginStatus = 200;
    fakeServer({
      'POST /auth/register': { status: 201, body: { detail: 'Account created' } },
      'POST /auth/login': () => ({ status: loginStatus, body: { access_token: 'jwt' } }),
      ...dashboard,
    });
    const register = async () => {
      await userEvent.type(
        screen.getByLabelText(/email/i, { selector: 'input' }),
        'ada@example.com',
      );
      await userEvent.type(
        screen.getByLabelText(/password/i, { selector: 'input' }),
        'correct horse',
      );
      await userEvent.click(screen.getByRole('button', { name: 'Create my account' }));
    };

    const first = renderApp('/register');
    await register();
    expect(await screen.findByRole('heading', { name: 'Latest runs' })).toBeInTheDocument();
    first.unmount();
    localStorage.clear();

    loginStatus = 403;
    renderApp('/register');
    await register();
    expect(
      await screen.findByText('Account created. One last step: confirm it.'),
    ).toBeInTheDocument();
  });

  it('logs in when GitHub sends the user back with a token', async () => {
    fakeServer(dashboard);
    renderApp('/login#token=jwt-from-github');

    expect(await screen.findByRole('heading', { name: 'Latest runs' })).toBeInTheDocument();
    expect(localStorage.getItem('area.token')).toBe('jwt-from-github');
  });

  it('explains why a login with GitHub failed, and when it is not set up', async () => {
    fakeServer({ 'GET /auth/github': { status: 404, body: { detail: 'Unknown service' } } });
    renderApp('/login#error=no_email');
    expect(screen.getByRole('alert')).toHaveTextContent(
      'Your GitHub account has no verified primary email.',
    );

    await userEvent.click(screen.getByRole('button', { name: 'Continue with GitHub' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      "Logging in with GitHub isn't set up on this server.",
    );
  });

  it('explains a wrong password and an unconfirmed account', async () => {
    let status = 401;
    fakeServer({ 'POST /auth/login': () => ({ status, body: { detail: 'x' } }) });
    renderApp('/login');

    await logIn('ada@example.com', 'nope');
    expect(await screen.findByRole('alert')).toHaveTextContent('Wrong email or password');

    status = 403;
    await userEvent.click(screen.getByRole('button', { name: 'Log in' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent("isn't confirmed"));
    expect(screen.getByRole('link', { name: 'Confirm it' })).toHaveAttribute('href', '/confirm');
  });

  it('confirms the account straight from a ?token= link', async () => {
    const fetch = fakeServer({ 'POST /auth/confirm': { body: { message: 'ok' } } });
    renderApp('/confirm?token=abc');

    expect(await screen.findByRole('heading', { name: "You're in" })).toBeInTheDocument();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(JSON.parse(fetch.mock.calls[0][1].body as string)).toEqual({ token: 'abc' });
  });

  it('has no axe violations on the login page', async () => {
    fakeServer({});
    const { container } = renderApp('/login');
    const results = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results.violations.map((violation) => violation.id)).toEqual([]);
  });
});
