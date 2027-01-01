export function synchronizeArticleMetrics(html,words){
 if(!Number.isInteger(words)||words<1)throw Error('Invalid article word count');
 const minutes=Math.ceil(words/170);
 let found=0;
 const result=html.replace(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g,(tag,json)=>{
  const data=JSON.parse(json);
  if(data['@type']!=='BlogPosting')return tag;
  found++;
  data.wordCount=words;
  data.timeRequired='PT'+minutes+'M';
  return '<script type="application/ld+json">'+JSON.stringify(data,null,2)+'</script>';
 });
 if(found!==1)throw Error('Expected exactly one BlogPosting schema');
 // The visible header must agree with the registry and BlogPosting fields.
 // Only normalize the known metadata span before the article body; preserve editorial copy.
 const articleStart=result.search(/<article\b/i);
 const headerEnd=articleStart<0?result.length:articleStart;
 const unit=minutes>=3&&minutes<=10?'دقائق':'دقيقة';
 const header=result.slice(0,headerEnd).replace(/<div class="art-meta">[\s\S]*?<\/div>/g,block=>
  block.replace(/<span>⏱️\s*\d+\s+(?:دقيقة|دقائق)\s+قراءة<\/span>/g,
   '<span>⏱️ '+minutes+' '+unit+' قراءة</span>')
 );
 return header+result.slice(headerEnd);
}
