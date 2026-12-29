"""Small read-only interface to system libnetcdf (classic and NetCDF4)."""
import ctypes as C
import ctypes.util
from pathlib import Path
import numpy as np
from math import prod

# C API declared for type and size safety.
lib = C.CDLL(ctypes.util.find_library("netcdf") or "libnetcdf.so.22")
I, Z, P, S, D = C.c_int, C.c_size_t, C.c_void_p, C.c_char_p, C.c_double
def bind(name, args, rest=I):
    fn = getattr(lib, name)
    fn.argtypes = args
    fn.restype = rest
    return fn
strerror = bind("nc_strerror", [I], S)
open_ = bind("nc_open", [S,I,C.POINTER(I)])
close = bind("nc_close", [I])
inq = bind("nc_inq", [I,C.POINTER(I),C.POINTER(I),C.POINTER(I),C.POINTER(I)])
inq_dim = bind("nc_inq_dim", [I,I,P,C.POINTER(Z)])
inq_var = bind("nc_inq_var", [I,I,P,C.POINTER(I),C.POINTER(I),C.POINTER(I),C.POINTER(I)])
inq_attname = bind("nc_inq_attname",[I,I,I,P])
inq_att = bind("nc_inq_att",[I,I,S,C.POINTER(I),C.POINTER(Z)])
get_att_text = bind("nc_get_att_text",[I,I,S,P])
get_att_double = bind("nc_get_att_double",[I,I,S,P])
get_att_string = bind("nc_get_att_string",[I,I,S,P])
free_string = bind("nc_free_string",[Z,P])
get_var_double = bind("nc_get_var_double",[I,I,P])
inq_format=bind("nc_inq_format",[I,C.POINTER(I)])
inq_grps=bind("nc_inq_grps",[I,C.POINTER(I),P])
get_var_text=bind("nc_get_var_text",[I,I,P])
get_var_string=bind("nc_get_var_string",[I,I,P])
def ck(code):
    if code: raise RuntimeError(strerror(code).decode())
TYPE={1:"byte",2:"char",3:"short",4:"int",5:"float",6:"double",7:"ubyte",8:"ushort",9:"uint",10:"int64",11:"uint64",12:"string"}
DEFAULT_FILL={1:-127,3:-32767,4:-2147483647,5:float(np.float32(9.969209968386869e36)),6:9.969209968386869e36,7:255,8:65535,9:4294967295,10:-9223372036854775806,11:18446744073709551614}
def attrs(nc,vid,count):
    out={}
    for i in range(count):
        name=C.create_string_buffer(257);ck(inq_attname(nc,vid,i,name));n=name.value
        typ=I();length=Z();ck(inq_att(nc,vid,n,C.byref(typ),C.byref(length)))
        if length.value>1000000:raise ValueError("unusually large attribute")
        if typ.value==2:
            arr=C.create_string_buffer(length.value+1);ck(get_att_text(nc,vid,n,arr));obj=arr.raw[:length.value].decode("utf-8","replace")
        elif typ.value==12:
            arr=(S*length.value)();ck(get_att_string(nc,vid,n,arr));obj=[(x or b"").decode("utf-8","replace") for x in arr];ck(free_string(length.value,arr));obj=obj[0] if len(obj)==1 else obj
        else:
            arr=np.empty(length.value,dtype=np.float64);ck(get_att_double(nc,vid,n,arr.ctypes.data));obj=arr.tolist();obj=obj[0] if len(obj)==1 else obj
        out[n.decode()]=obj
    return out

def read(path):
    handle=I();ck(open_(str(path).encode(),0,C.byref(handle)));nc=handle.value
    try:
        nd,nv,na,unlim=I(),I(),I(),I();ck(inq(nc,C.byref(nd),C.byref(nv),C.byref(na),C.byref(unlim)))
        fmt=I();ck(inq_format(nc,C.byref(fmt)));grp=I();rc=inq_grps(nc,C.byref(grp),None)
        if rc==0 and grp.value:raise ValueError("nested groups require explicit review")
        dims=[]
        for i in range(nd.value):
            name=C.create_string_buffer(257);n=Z();ck(inq_dim(nc,i,name,C.byref(n)));dims.append((name.value.decode(),n.value))
        g=attrs(nc,-1,na.value);variables={}
        for i in range(nv.value):
            name=C.create_string_buffer(257);t,ndim,natt=I(),I(),I();ids=(I*1024)()
            ck(inq_var(nc,i,name,C.byref(t),C.byref(ndim),ids,C.byref(natt)))
            d=[dims[ids[j]] for j in range(ndim.value)];shape=tuple(k[1] for k in d);count=prod(shape)
            if count>30000000:raise ValueError("variable exceeds inspection budget")
            att=attrs(nc,i,natt.value);entry=dict(type=TYPE.get(t.value,"unsupported"),dimensions=[k[0] for k in d],shape=shape,attrs=att)
            if t.value in DEFAULT_FILL:
                raw=np.empty(shape,dtype=np.float64);ck(get_var_double(nc,i,raw.ctypes.data))
                invalid=~np.isfinite(raw)
                for key in ("_FillValue","missing_value"):
                    if key in att:
                        for fill in np.atleast_1d(att[key]):
                            invalid|=(raw==fill)
                if "_FillValue" not in att:invalid|=(raw==DEFAULT_FILL[t.value])
                data=raw*att.get("scale_factor",1.)+att.get("add_offset",0.)
                invalid|=~np.isfinite(data)
                entry["raw"]=raw;entry["mask"]=invalid;entry["data"]=np.where(invalid,np.nan,data)
            elif t.value==2:
                arr=C.create_string_buffer(count);ck(get_var_text(nc,i,arr));entry["text_bytes"]=arr.raw
            elif t.value==12:
                arr=(S*count)();ck(get_var_string(nc,i,arr));entry["text_strings"]=[(x or b"").decode("utf-8","replace") for x in arr];ck(free_string(count,arr))
            else:raise ValueError("unsupported variable type "+str(t.value))
            variables[name.value.decode()]=entry
        return dict(format=fmt.value,dims=dict(dims),attrs=g,variables=variables)
    finally:ck(close(nc))
