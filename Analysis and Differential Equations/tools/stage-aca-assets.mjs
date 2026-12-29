import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { stageAssets } from './stage-course.mjs';

stageAssets({
  code: 'ACA', chapters: 15,
  checkOpenings(_openings, root) {
    assert(readFileSync(join(root,'config/aca-volume.tex')).equals(readFileSync(join(root,'../Advanced Complex Analysis/config/aca-volume.tex'))));
  }
});
