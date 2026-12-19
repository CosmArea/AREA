// Adds the DOM matchers (toBeInTheDocument...) to expect, and unmounts each test's render.
import '@testing-library/jest-dom/vitest';
import { cleanup } from '@testing-library/react';
import { afterEach } from 'vitest';

afterEach(() => {
  cleanup();
});
