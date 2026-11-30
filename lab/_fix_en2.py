import io,sys
sys.stdout.reconfigure(encoding="utf-8")
p="scripts/l10n_en.gd"
s=io.open(p,encoding="utf-8").read()
s=s.replace('"《The Water Ledger》"','"The Water Ledger"').replace('"《Zhou Youtian\'s Accounts》"','"Zhou Youtian\'s Accounts"')
io.open(p,"w",encoding="utf-8",newline="\n").write(s)
print("fixed")
