// Runs every browser test in turn; stops at the first failure.
const { spawnSync } = require('child_process')
const path = require('path')

// "startup" goes first: it expects the untouched demo data.
for (const name of ['startup', 'accounts', 'board', 'events', 'messages', 'teams']) {
  console.log(`\n${name}`)
  const { status } = spawnSync(process.execPath, [path.join(__dirname, `${name}.cjs`)], {
    stdio: 'inherit',
  })
  if (status !== 0) process.exit(1)
}
