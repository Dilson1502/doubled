/**
 * @file Start the page.
 */

import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';

import {App} from './app.tsx';
import './styles/main.css';

const root = document.getElementById('root');
if (!root) throw new Error('Missing element: root');
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
