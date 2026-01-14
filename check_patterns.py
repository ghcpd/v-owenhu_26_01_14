import re
s=open('input.py','r',encoding='utf-8').read()
patterns=[(re.compile(r"pickle\.load"),'pickle'),(re.compile(r"LOCAL_ENCRYPTION_KEY\s*="),'localkey_assign'),(re.compile(r"LOCAL_ENCRYPTION_KEY\b"),'localkey_word'),(re.compile(r"shell\s*=\s*True"),'shell')]
for p,n in patterns:
    m=p.search(s)
    if m:
        print(n,'matched at',m.start(),repr(s[m.start():m.start()+80]))
    else:
        print(n,'no match')
