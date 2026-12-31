/**
 * @file Start the page.
 */

import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';

import '@fontsource/press-start-2p';
import '@fontsource/vt323';

import {Start} from './start.tsx';
import './styles/main.css';
import './styles/screens.css';
import './styles/map.css';
import './styles/manual.css';

const root = document.getElementById('root');
if (!root) throw new Error('Missing element: root');
createRoot(root).render(
  <StrictMode>
    <Start />
  </StrictMode>,
);
