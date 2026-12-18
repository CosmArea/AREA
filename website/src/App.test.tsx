import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import App from './App';

describe('App', () => {
  it('renders the home page', () => {
    render(<App />);

    expect(screen.getByRole('heading', { name: 'Get started' })).toBeInTheDocument();
  });

  it('increments the counter on click', () => {
    render(<App />);

    fireEvent.click(screen.getByRole('button', { name: /count is 0/i }));

    expect(screen.getByRole('button', { name: /count is 1/i })).toBeInTheDocument();
  });
});
