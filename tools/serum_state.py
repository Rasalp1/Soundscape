"""Small, strict codec for the observed Serum 2.1.5 XferJson/CBOR state.

No plugin binaries or factory audio are modified. Reject unsupported encodings.
"""
import hashlib
import json
import struct
import subprocess


def decode_cbor(data):
    offset = 0
    def take(n):
        nonlocal offset
        value = data[offset:offset+n]
        if len(value) != n: raise ValueError('Truncated CBOR')
        offset += n
        return value
    def read():
        b = take(1)[0]; major, info = b >> 5, b & 31
        if major == 7:
            if info in (20,21,22): return {20:False,21:True,22:None}[info]
            if info in (25,26,27):
                size, fmt = {25:(2,'>e'),26:(4,'>f'),27:(8,'>d')}[info]
                return struct.unpack(fmt,take(size))[0]
            raise ValueError('Unsupported CBOR simple value')
        if info < 24: n = info
        elif info in (24,25,26,27): n = int.from_bytes(take(1 << (info-24)), 'big')
        else: raise ValueError('Indefinite CBOR unsupported')
        if major == 0:return n
        if major == 1:return -1-n
        if major == 2:return take(n)
        if major == 3:return take(n).decode()
        if major == 4:return [read() for _ in range(n)]
        if major == 5:
            result={}
            for _ in range(n):
                key=read();result[key]=read()
            return result
        raise ValueError('Unsupported CBOR major type')
    result=read()
    if offset != len(data):raise ValueError('Trailing CBOR data')
    return result


def encode_cbor(value):
    def head(major,n):
        if n<24:return bytes([(major<<5)|n])
        for info,size in ((24,1),(25,2),(26,4),(27,8)):
            if n < 1<<(size*8):return bytes([(major<<5)|info])+n.to_bytes(size,'big')
        raise ValueError('CBOR integer overflow')
    if value is None:return b'\xf6'
    if isinstance(value,bool):return b'\xf5' if value else b'\xf4'
    if isinstance(value,int):return head(0,value) if value>=0 else head(1,-1-value)
    if isinstance(value,float):return b'\xfb'+struct.pack('>d',value)
    if isinstance(value,str):
        b=value.encode();return head(3,len(b))+b
    if isinstance(value,bytes):return head(2,len(value))+value
    if isinstance(value,list):return head(4,len(value))+b''.join(map(encode_cbor,value))
    if isinstance(value,dict):return head(5,len(value))+b''.join(encode_cbor(k)+encode_cbor(v) for k,v in value.items())
    raise TypeError(type(value))


def unpack(blob):
    if blob[:9]!=b'XferJson\0':raise ValueError('Not XferJson')
    size=struct.unpack_from('<Q',blob,9)[0]
    header=json.loads(blob[17:17+size]);offset=17+size
    length,encoding=struct.unpack_from('<II',blob,offset)
    if encoding!=2:raise ValueError('Unsupported compression')
    raw=subprocess.run(['zstd','-dq','-c'],input=blob[offset+8:],capture_output=True,check=True).stdout
    if len(raw)!=length:raise ValueError('Invalid state length')
    return header,decode_cbor(raw)


def pack(header,state):
    raw=encode_cbor(state);header=dict(header,hash=hashlib.md5(raw).hexdigest())
    meta=json.dumps(header,separators=(',',':')).encode()
    compressed=subprocess.run(['zstd','-q','-c'],input=raw,capture_output=True,check=True).stdout
    return b'XferJson\0'+struct.pack('<Q',len(meta))+meta+struct.pack('<II',len(raw),2)+compressed
