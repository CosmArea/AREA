// Tests live outside src/app: expo-router would turn every file there into a route.
import { describe, expect, it } from '@jest/globals';
import { render, screen } from '@testing-library/react-native';

import HomeScreen from '@/app/index';

describe('HomeScreen', () => {
  it('renders the welcome title', async () => {
    await render(<HomeScreen />);

    expect(screen.getByText(/Welcome to/)).toBeOnTheScreen();
  });
});
