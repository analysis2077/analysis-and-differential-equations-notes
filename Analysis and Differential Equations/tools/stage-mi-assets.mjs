import assert from 'node:assert/strict';
import { stageAssets } from './stage-course.mjs';

stageAssets({
  code: 'MI', chapters: 6,
  checkOpenings(openings) {
    assert.equal(openings[3].banner,'assets/cg/abydos/chapter/M-ch6.jpg');
    assert.equal(openings[5].banner,'assets/cg/abydos/chapter/M-ch4.jpg');
  }
});
