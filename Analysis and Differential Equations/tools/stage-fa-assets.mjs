import assert from 'node:assert/strict';
import { stageAssets } from './stage-course.mjs';

stageAssets({
  code: 'FA', chapters: 11, noPortrait: '11',
  checkOpenings(openings) {
    assert.equal(openings[2].banner,'assets/cg/hyakkiyako/chapter/F-ch3.png');
  }
});
