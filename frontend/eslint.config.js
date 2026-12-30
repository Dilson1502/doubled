/**
 * @file Set the style rules that Prettier does not cover, after the Google
 * TypeScript Style Guide.
 */

import jsdoc from 'eslint-plugin-jsdoc';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

const DOCUMENTED = {
  ArrowFunctionExpression: false,
  ClassDeclaration: true,
  FunctionDeclaration: true,
  MethodDefinition: true,
};

export default tseslint.config(
  {ignores: ['dist', 'node_modules']},
  {
    files: ['**/*.{js,ts,tsx}'],
    extends: [
      tseslint.configs.strict,
      jsdoc.configs['flat/recommended-typescript-error'],
      reactHooks.configs.flat.recommended,
    ],
    rules: {
      'curly': ['error', 'multi-line'],
      'eqeqeq': 'error',
      'no-magic-numbers': [
        'error',
        {enforceConst: true, ignore: [-1, 0, 1, 2], ignoreArrayIndexes: true},
      ],
      'prefer-const': 'error',
      '@typescript-eslint/explicit-module-boundary-types': 'error',
      // Require a description, the arguments and the return of every function.
      'jsdoc/require-jsdoc': ['error', {require: DOCUMENTED}],
      'jsdoc/require-description': [
        'error',
        {contexts: Object.keys(DOCUMENTED).slice(1)},
      ],
      // Describe the properties of a component where their type is declared.
      'jsdoc/require-param': [
        'error',
        {checkDestructured: false, checkDestructuredRoots: false},
      ],
      'jsdoc/check-param-names': ['error', {checkDestructured: false}],
      'jsdoc/tag-lines': 'off',
    },
    settings: {jsdoc: {tagNamePreference: {returns: 'return'}}},
  },
  {
    // Allow plain numbers in the tests, where they are the examples.
    files: ['tests/**'],
    rules: {'no-magic-numbers': 'off'},
  },
);
