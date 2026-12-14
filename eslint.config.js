// Shared ESLint config for the two clients (website/ and mobile/).
// ESLint 9: eslint-plugin-react and eslint-plugin-jsx-a11y do not support ESLint 10 yet.
import js from '@eslint/js';
import prettier from 'eslint-config-prettier';
import jsxA11y from 'eslint-plugin-jsx-a11y';
import react from 'eslint-plugin-react';
import reactHooks from 'eslint-plugin-react-hooks';
import globals from 'globals';
import tseslint from 'typescript-eslint';

const sources = ['website/**/*.{js,jsx,ts,tsx}', 'mobile/**/*.{js,jsx,ts,tsx}'];

export default tseslint.config(
  {
    ignores: [
      '**/node_modules/**',
      '**/dist/**',
      '**/build/**',
      '**/.expo/**',
      'mobile/android/**',
      'mobile/ios/**',
      'docs/**',
      'site/**',
    ],
  },

  // Base for both clients: JavaScript, TypeScript, React and the rules of hooks.
  {
    files: sources,
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      react.configs.flat.recommended,
      react.configs.flat['jsx-runtime'],
    ],
    plugins: { 'react-hooks': reactHooks },
    // Both clients use React 19.3; "detect" would look for react in the root node_modules.
    settings: { react: { version: '19.3' } },
    rules: {
      'react-hooks/rules-of-hooks': 'error',
      'react-hooks/exhaustive-deps': 'warn',
      '@typescript-eslint/no-unused-vars': [
        'error',
        { argsIgnorePattern: '^_', varsIgnorePattern: '^_', ignoreRestSiblings: true },
      ],
    },
  },

  // Web client: runs in the browser, and its HTML elements must be accessible (WCAG, #47).
  {
    files: ['website/**/*.{js,jsx,ts,tsx}'],
    extends: [jsxA11y.flatConfigs.recommended],
    languageOptions: { globals: globals.browser },
  },
  {
    files: ['website/vite.config.ts'],
    languageOptions: { globals: globals.node },
  },

  // Mobile client: React Native, where images are loaded with require('./image.png').
  {
    files: ['mobile/**/*.{js,jsx,ts,tsx}'],
    languageOptions: { globals: { ...globals.browser, __DEV__: 'readonly' } },
    rules: { '@typescript-eslint/no-require-imports': 'off' },
  },
  {
    files: ['mobile/scripts/**/*.js'],
    languageOptions: { globals: globals.node, sourceType: 'commonjs' },
  },

  // Last: turn off the style rules that Prettier handles.
  prettier,
);
