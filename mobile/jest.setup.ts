// Reanimated needs its native module, which does not exist under Jest, and its shipped mock fails to
// load in this version. Components that animate with it are replaced by an empty view in tests.
import { jest } from '@jest/globals';

jest.mock('@/components/animated-icon', () => ({ AnimatedIcon: () => null }));
