import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { StationExplorerApp } from './StationExplorerApp';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <StationExplorerApp />
  </StrictMode>,
);
