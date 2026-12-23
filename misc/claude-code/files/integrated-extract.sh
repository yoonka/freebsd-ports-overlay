extract_graph() {
    "$PYTHON" - "$1" "$2" <<'PY'
import struct,subprocess,sys
src,dest=sys.argv[1:]
lines=subprocess.check_output(['readelf','-SW',src],text=True).splitlines()
row,=[s.split('.bun ')[1].split() for s in lines if ' .bun ' in s]
offset,size=[int(x,16) for x in row[2:4]]
with open(src,'rb') as f:
    f.seek(offset)
    b=f.read(size)
assert len(b)==size and struct.unpack_from('<Q',b)[0]==size-8
with open(dest,'xb') as f:
    f.write(b)
PY
}
