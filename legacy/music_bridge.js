const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const http = require('http');

const MUSIC_DL_PORT = 9090;
const MUSIC_DL_EXE = path.join(__dirname, 'tools', 'music-dl.exe');

let musicDlProcess = null;

function isMusicBackendReady() {
  return new Promise((resolve) => {
    const req = http.get(`http://XXX.XX.XX.XX:${MUSIC_DL_PORT}/music/healthz`, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.setTimeout(2000, () => { req.destroy(); resolve(false); });
  });
}

async function startMusicBackend() {
  if (await isMusicBackendReady()) {
    console.log('[MUSIC] backend already running');
    return true;
  }
  if (!fs.existsSync(MUSIC_DL_EXE)) {
    console.error('[MUSIC] executable not found:', MUSIC_DL_EXE);
    return false;
  }
  musicDlProcess = spawn(MUSIC_DL_EXE, ['web', '--port', String(MUSIC_DL_PORT), '--no-browser'], {
    cwd: __dirname,
    stdio: 'pipe',
    windowsHide: true
  });
  musicDlProcess.stdout.on('data', (d) => {
    const line = d.toString().trim();
    if (line) console.log('[MUSIC-DL]', line);
  });
  musicDlProcess.stderr.on('data', (d) => {
    const line = d.toString().trim();
    if (line) console.error('[MUSIC-DL]', line);
  });
  musicDlProcess.on('exit', (code) => {
    console.log('[MUSIC] backend exited, code:', code);
    musicDlProcess = null;
  });
  musicDlProcess.on('error', (err) => {
    console.error('[MUSIC] backend spawn error:', err.message);
  });

  for (let i = 0; i < 30; i++) {
    if (await isMusicBackendReady()) {
      console.log('[MUSIC] backend ready on port', MUSIC_DL_PORT);
      return true;
    }
    await new Promise(r => setTimeout(r, 500));
  }
  console.error('[MUSIC] backend failed to become ready within 15s');
  return false;
}

function stopMusicBackend() {
  if (musicDlProcess && !musicDlProcess.killed) {
    musicDlProcess.kill();
  }
}

module.exports = { startMusicBackend, stopMusicBackend, MUSIC_DL_PORT };
