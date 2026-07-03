/**
 * src/main.jsx
 * ------------
 * React application entry point.
 * Mounts the <App /> component into the #root div from index.html.
 */

import React from 'react';
import { createRoot } from 'react-dom/client';
import './index.css';
import App from './App';

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
