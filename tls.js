// HTTPS in front of the web UI, so the password is not readable on the shared WiFi. Raw pipe: WebSockets work too.
const tls = require('tls'), net = require('net'), fs = require('fs');
const dir = __dirname + '/tls/';
tls.createServer({ key: fs.readFileSync(dir + 'key.pem'), cert: fs.readFileSync(dir + 'cert.pem') }, (a) => {
  const b = net.connect(process.env.SERVER_PORT || 3001, '127.0.0.1');
  a.on('error', () => b.destroy()).on('close', () => b.destroy());
  b.on('error', () => a.destroy()).on('close', () => a.destroy());
  a.pipe(b).pipe(a);
}).on('tlsClientError', () => {}).listen(process.env.HTTPS_PORT || 8443, process.env.BIND || '0.0.0.0');
