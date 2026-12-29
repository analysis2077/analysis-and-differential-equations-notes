import assert from 'node:assert/strict';
import { stageChapters } from './stage-course.mjs';

stageChapters({
  code: 'BPDE', part: 'III', chapters: 9, sections: 50, count: 682,
  definitions: 1, references: 1, commands: ['eqref'],
  checkChapter({source, chapter}, text) {
    assert.equal(source.endsWith('-final.tex'), ['1','9'].includes(chapter),source);
    assert.equal((text.match(/\\BPDEChapterNumber\{/g) ?? []).length,chapter==='1'?10:0);
    assert.equal((text.match(/\\BPDEDetailBookmark\{/g) ?? []).length,({'7':4,'8':1})[chapter] ?? 0);
    assert.equal((text.match(/\\begin\{tikzpicture\}/g) ?? []).length,chapter==='2'?11:0);
  }
});
