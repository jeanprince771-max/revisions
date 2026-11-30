import re
d='/home/user/revisions/prospection/parcours-commerciaux/'
t=open(d+'src/template.html',encoding='utf-8').read()
js=open('/home/user/revisions/.claude/skills/html-word/submit-handler.js',encoding='utf-8').read()
t=t.replace('/*SUBMIT_HANDLER*/',js)
open(d+'parcours-commerciaux-svg-diagrams.html','w',encoding='utf-8').write(t)
title=re.search(r'<title>.*?</title>',t).group(0)
a1=re.search(r'<!--A1-->(.*?)<!--/A1-->',t,re.S).group(1)
a2=re.search(r'<!--A2-->(.*?)<!--/A2-->',t,re.S).group(1)
open(d+'index.html','w',encoding='utf-8').write(title+'\n'+a1.strip()+'\n\n'+a2.strip()+'\n')
print('ok')
