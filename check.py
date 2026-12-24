from shape import shape
import sys; sys.argv=['x']
ks=[l.split(' = ')[0] for l in open('src/slop.txt') if l[0] not in '# ']
bad=[k for k in ks if shape(k)==k]; print('no-op:',bad)
leak=[k for k in ks if '<' in shape('This is a '+k+'. The '+k)]; print('leaks:',leak)
import re
art=[k for k in ks if re.search(r'\b(a [aeio]|an [^aeiou])',shape('see a '+k+' b'))]; print('article:',[(k,shape('see a '+k+' b')) for k in art])
t=open('samples.txt').read().replace('\n',' '); print('calt off identity:',shape(t,False)==t)
for w in ['because','reuse','goods','mandate','Thebes',"dog's",'andré','user2','naïve']: print(w,'->',shape(w))
