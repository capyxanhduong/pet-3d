import '@fontsource/be-vietnam-pro/800.css';
import {continueRender, delayRender} from 'remotion';

export const FONT = '"Be Vietnam Pro", sans-serif';
export const INK = '#18181B';

// Bundled font, no network. The sample text pulls in the Latin and the Vietnamese subset.
const handle = delayRender('Loading Be Vietnam Pro');
document.fonts
  .load(`800 72px ${FONT}`, 'Aa1 ĐđẮắỆệỮữ')
  .then((faces) => {
    if (faces.length === 0) {
      throw new Error('Be Vietnam Pro did not load');
    }
    continueRender(handle);
  });
