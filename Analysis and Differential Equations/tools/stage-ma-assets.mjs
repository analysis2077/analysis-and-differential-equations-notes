import assert from 'node:assert/strict';
import { stageAssets } from './stage-course.mjs';

stageAssets({
  code: 'MA', chapters: 15,
  checkOpenings(openings) {
    assert.equal(openings[13].portrait,'assets/character/Neru.png');
  }
});
