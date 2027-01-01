import test from 'node:test';
import assert from 'node:assert/strict';
import {synchronizeArticleMetrics} from '../scripts/article-metrics.mjs';
const schema=(data)=>'<script type="application/ld+json">'+JSON.stringify(data)+'</script>';
test('1738 words yields 11 minutes and preserves approved body, dates and URLs',()=>{
 const html='<article>Approved text</article>'+schema({'@type':'BlogPosting',timeRequired:'PT10M',wordCount:1738,datePublished:'__PUBLICATION_DATE_ISO__',url:'https://kun-online.com/blog/test'});
 const result=synchronizeArticleMetrics(html,1738);
 assert(result.startsWith('<article>Approved text</article>'));
 const data=JSON.parse(result.match(/<script[^>]*>([\s\S]*)<\/script>/)[1]);
 assert.equal(data.timeRequired,'PT11M');assert.equal(data.wordCount,1738);
 assert.equal(data.datePublished,'__PUBLICATION_DATE_ISO__');assert.equal(data.url,'https://kun-online.com/blog/test');
 assert.equal(synchronizeArticleMetrics(result,1738),result);
});
test('does not alter other structured data',()=>{
 const other=schema({'@type':'Organization',name:'KUN'});
 assert(synchronizeArticleMetrics(other+schema({'@type':'BlogPosting'}),170).startsWith(other));
});
test('fails closed on missing, duplicate or invalid schemas',()=>{
 assert.throws(()=>synchronizeArticleMetrics('<article>body</article>',100));
 assert.throws(()=>synchronizeArticleMetrics(schema({'@type':'BlogPosting'})+schema({'@type':'BlogPosting'}),100));
 assert.throws(()=>synchronizeArticleMetrics('<script type="application/ld+json">{</script>',100));
 assert.throws(()=>synchronizeArticleMetrics(schema({'@type':'BlogPosting'}),0));
});

test('visible reading label matches schema and does not change editorial text',()=>{
 const original='<div class="art-meta"><span>📅 __PUBLICATION_DATE_AR__</span><span>⏱️ 13 دقيقة قراءة</span></div>'+
  '<article><p>⏱️ 13 دقيقة قراءة</p></article>'+
  schema({'@type':'BlogPosting',timeRequired:'PT10M',wordCount:1738});
 const normalized=synchronizeArticleMetrics(original,1738);
 assert.ok(normalized.includes('<span>⏱️ 11 دقيقة قراءة</span>'));
 assert.ok(normalized.includes('<article><p>⏱️ 13 دقيقة قراءة</p></article>'));
 assert.ok(normalized.includes('__PUBLICATION_DATE_AR__'));
 assert.ok(normalized.includes('"timeRequired": "PT11M"'));
 assert.equal(synchronizeArticleMetrics(normalized,1738),normalized);
 assert.ok(synchronizeArticleMetrics(original,1600).includes('<span>⏱️ 10 دقائق قراءة</span>'));
});
