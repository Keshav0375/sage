# E2-T10 valkey probe raw output

## Commands
```
docker run -d --rm --name e2t10-vk -p 127.0.0.1:0:6379 valkey/valkey:8.1.13-alpine@sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1 valkey-server --save "" --appendonly no   # exit 0
docker port e2t10-vk 6379   # exit 0, output 127.0.0.1:33040
PORT=33040 venv/bin/python vk_probe.py > probe.out 2>&1   # exit 0
venv/bin/mypy --strict --warn-return-any --python-version 3.12 vk_typed.py > mypy.out 2>&1   # exit 1 (expected)
docker stop e2t10-vk   # exit 0
```

## Exit codes
run=0 port=0 probe=0 mypy=1 stop=0

## probe.out (full)
```
python 3.12.16 (main, Oct 26 2026, 13:59:40) [Clang 23.1.3 ] valkey 6.2.0
--- A config
kwargs {'socket_connect_timeout': 0.05, 'socket_timeout': 0.05, 'retry': <valkey.asyncio.retry.Retry object at 0x106eeddc0>, 'host': '127.0.0.1', 'port': 33040, 'db': 0}
retries 0 retry_on_error [] retry_on_timeout False hc 0 st 0.05 ct 0.05 decode False max 2147483648
DEFAULTS retries 0 retry_on_error [] retry_on_timeout False st 5 ct 5 hc 0
redis://h/0 -> Connection st 0.05 <valkey.asyncio.client.Valkey(<valkey.asyncio.connection.ConnectionPool(<valkey.asyncio.connection.Connection(host=h,port=6379,db=0)>)>)> 
rediss://u:secretpw@h:6379/0 -> SSLConnection st 0.05 <valkey.asyncio.client.Valkey(<valkey.asyncio.connection.ConnectionPool(<valkey.asyncio.connection.SSLConnection(host=h,port=6379,db=0)>)>)>  check_hostname=False verify_mode=<VerifyMode.CERT_REQUIRED: 2>
valkey://h -> Connection st 0.05 <valkey.asyncio.client.Valkey(<valkey.asyncio.connection.ConnectionPool(<valkey.asyncio.connection.Connection(host=h,port=6379,db=0)>)>)> 
http://x:secretpw@h -> RAISE ValueError Valkey URL must specify one of the following schemes ['valkey', 'valkeys', 'redis', 'rediss', 'unix']
redis://h/0?socket_timeout=9 -> Connection st 9.0 <valkey.asyncio.client.Valkey(<valkey.asyncio.connection.ConnectionPool(<valkey.asyncio.connection.Connection(host=h,port=6379,db=0)>)>)> 
redis://u:secretpw@h:notaport/0 -> RAISE ValueError Port could not be cast to integer value as 'notaport'
redis://h/abc -> Connection st 0.05 <valkey.asyncio.client.Valkey(<valkey.asyncio.connection.ConnectionPool(<valkey.asyncio.connection.Connection(host=h,port=6379,db=0)>)>)> 
redis://[::1/0 -> RAISE ValueError Invalid IPv6 URL
redis://u:secretpw@[bad/0 -> RAISE ValueError Invalid IPv6 URL
rediss check_hostname kw -> True
[A ssl kw on redis://] 0ms RAISE builtins.TypeError mro=['TypeError', 'Exception', 'BaseException'] str="AbstractConnection.__init__() got an unexpected keyword argument 'ssl_check_hostname'"
A in_use after TypeError 0
--- B build opens nothing
accepts after build 0
accepts after get 1 handshake [b'CLIENT SETINFO', b'CLIENT SETINFO', b'GET k']
[N get after aclose] 1ms OK b'v:k'
accepts after reuse 2
--- C-G connect/read
[C refused] 0ms RAISE valkey.exceptions.ConnectionError mro=['ConnectionError', 'ValkeyError', 'Exception', 'BaseException'] str="Error 61 connecting to 127.0.0.1:1. Connect call failed ('127.0.0.1', 1)."
[C refused localhost] 6ms RAISE valkey.exceptions.ConnectionError mro=['ConnectionError', 'ValkeyError', 'Exception', 'BaseException'] str="Error Multiple exceptions: [Errno 61] Connect call failed ('::1', 1, 0, 0), [Errno 61] Connect call failed ('127.0.0.1', 1) connecting to localhost:1."
[D dns] 7ms RAISE valkey.exceptions.ConnectionError mro=['ConnectionError', 'ValkeyError', 'Exception', 'BaseException'] str='Error 8 connecting to nonexistent.invalid:6379. nodename nor servname provided, or not known.'
[E blackhole] 52ms RAISE valkey.exceptions.TimeoutError mro=['TimeoutError', 'ValkeyError', 'Exception', 'BaseException'] str='Timeout connecting to server'
[F silent] 53ms RAISE valkey.exceptions.TimeoutError mro=['TimeoutError', 'ValkeyError', 'Exception', 'BaseException'] str='Timeout reading from 127.0.0.1:54433'
accepts 1 [b'CLIENT SETINFO', b'CLIENT SETINFO']
[G slow handshake 40ms each] 169ms OK b'v'
[b'AUTH u', b'CLIENT SETINFO', b'CLIENT SETINFO', b'GET k']
[G 300ms handshake replies, long client 1s] 1210ms OK True
--- H-K server errors
[H loading] 2ms RAISE valkey.exceptions.BusyLoadingError mro=['BusyLoadingError', 'ConnectionError', 'ValkeyError', 'Exception', 'BaseException'] str='Valkey is loading the dataset in memory'
[I oom] 6ms RAISE valkey.exceptions.OutOfMemoryError mro=['OutOfMemoryError', 'ResponseError', 'ValkeyError', 'Exception', 'BaseException'] str="command not allowed when used memory > 'maxmemory'."
[I noperm key] 4ms RAISE valkey.exceptions.NoPermissionError mro=['NoPermissionError', 'ResponseError', 'ValkeyError', 'Exception', 'BaseException'] str='No permissions to access a key'
[I noperm cmd] 3ms RAISE valkey.exceptions.NoPermissionError mro=['NoPermissionError', 'ResponseError', 'ValkeyError', 'Exception', 'BaseException'] str="User lim has no permissions to run the 'set' command"
[I wrongpass] 2ms RAISE valkey.exceptions.AuthenticationError mro=['AuthenticationError', 'ConnectionError', 'ValkeyError', 'Exception', 'BaseException'] str='invalid username-password pair or user is disabled.'
[J unknown cmd] 2ms RAISE valkey.exceptions.ResponseError mro=['ResponseError', 'ValkeyError', 'Exception', 'BaseException'] str="unknown command 'NOSUCH', with args beginning with: 'fa:secretkey' 'secretvalue' "
[J wrongtype] 2ms RAISE valkey.exceptions.ResponseError mro=['ResponseError', 'ValkeyError', 'Exception', 'BaseException'] str='WRONGTYPE Operation against a key holding the wrong kind of value'
[K pipeline error text] 3ms RAISE valkey.exceptions.ResponseError mro=['ResponseError', 'ValkeyError', 'Exception', 'BaseException'] str="Command # 2 (INCRBY fa:list 1) of pipeline caused error: ('WRONGTYPE Operation against a key holding the wrong kind of value',)"
--- L decode
[L decode_responses=True non-utf8] 1ms RAISE builtins.UnicodeDecodeError mro=['UnicodeDecodeError', 'UnicodeError', 'ValueError', 'Exception', 'BaseException'] str="'utf-8' codec can't decode byte 0xff in position 0: invalid start byte"
[L default non-utf8] 1ms OK b'\xff\xfe'
[L encode surrogate] 1ms RAISE builtins.UnicodeEncodeError mro=['UnicodeEncodeError', 'UnicodeError', 'ValueError', 'Exception', 'BaseException'] str="'utf-8' codec can't encode character '\\udcff' in position 0: surrogates not allowed"
[L bool value] 1ms RAISE valkey.exceptions.DataError mro=['DataError', 'ValkeyError', 'Exception', 'BaseException'] str="Invalid input of type: 'bool'. Convert to a bytes, string, int or float first."
--- M late replies
[M timeout] 53ms RAISE valkey.exceptions.TimeoutError mro=['TimeoutError', 'ValkeyError', 'Exception', 'BaseException'] str='Timeout reading from 127.0.0.1:54452'
[M next] 1ms OK b'v:tenantB'
accepts 2
[M cancelled] 0ms RAISE asyncio.exceptions.CancelledError mro=['CancelledError', 'BaseException'] str=''
[M next after cancel] 2ms OK b'v:tenantB'
idle 1 in use 0
M stress against real server: random cancel
stress done=3149 failed=851 wrong=0 in_use=0
after stress wrong 0
--- O pool limit
['None', "ConnectionError('Too many connections')"]
--- Q server closed the pooled connection
[Q first get after kill] 1ms OK b'v'
[Q second get] 0ms OK b'v'
--- R types and xread
[R set] 1ms OK True
[R get] 0ms OK b'1'
[R missing] 0ms OK None
[R ttl] 0ms OK 10
[R incr] 0ms OK 1
[R expire] 0ms OK True
[R xread block 200ms on 50ms client] 53ms RAISE valkey.exceptions.TimeoutError mro=['TimeoutError', 'ValkeyError', 'Exception', 'BaseException'] str='Timeout reading from 127.0.0.1:33040'
[R xread block 200ms on 1s client] 287ms OK []
[R xread block == timeout] 205ms RAISE valkey.exceptions.TimeoutError mro=['TimeoutError', 'ValkeyError', 'Exception', 'BaseException'] str='Timeout reading from 127.0.0.1:33040'
--- P client reused on a second event loop
1 OK b'1'
2 RAISE RuntimeError Event loop is closed
3 OK b'1'
```

## mypy.out (full)
```
vk_typed.py:10: error: Returning Any from function declared to return "Valkey"  [no-any-return]
vk_typed.py:19: error: Returning Any from function declared to return "bytes | None"  [no-any-return]
vk_typed.py:41: note: Revealed type is "valkey.asyncio.client.Valkey"
vk_typed.py:42: note: Revealed type is "def (url: str, single_connection_client: bool =, auto_close_connection_pool: bool | None =, **kwargs: Any) -> Any"
vk_typed.py:43: note: Revealed type is "typing.Awaitable[Any] | Any"
vk_typed.py:44: note: Revealed type is "Any"
vk_typed.py:45: note: Revealed type is "def (close_connection_pool: bool | None =) -> typing.Coroutine[Any, Any, None]"
vk_typed.py:48: note: Revealed type is "Any"
vk_typed.py:52: error: "Valkey" expects no type arguments, but 1 given  [type-arg]
Found 3 errors in 1 file (checked 1 source file)
```
