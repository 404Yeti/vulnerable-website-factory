import crypto from 'crypto';
import { createApp } from './app';
import { loadConfig } from './config';
import { createPool, migrate, one } from './db/pool';
import { seed } from './seed/seed';
import { loadSlots } from './slots';

const FLAG_SHAPE = /^FLAG\{[A-Za-z0-9_-]{24,}\}$/;

async function main(): Promise<void> {
  const config = loadConfig();
  const slots = loadSlots();
  const db = createPool(config.databaseUrl);

  for (let attempt = 1; ; attempt += 1) {
    try {
      await db.query('SELECT 1');
      break;
    } catch (error) {
      if (attempt >= 30) throw error;
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
  }

  if (await migrate(db)) {
    const flag = process.env.LAB_FLAG || `FLAG{${crypto.randomBytes(24).toString('base64url')}}`;
    if (!FLAG_SHAPE.test(flag)) throw new Error('LAB_FLAG must look like FLAG{<24+ letters, digits, _ or ->}');
    const summary = await seed(db, { flag, playerPassword: process.env.LAB_PLAYER_PASSWORD, uploadDir: config.uploadDir });
    const digest = crypto.createHash('sha256').update(flag).digest('hex').slice(0, 12);
    console.log(`[seed] ${summary.orgs} workspaces, ${summary.users} users, ${summary.requests} requests; flag sha256 ${digest}…`);
    console.log(`[seed] player accounts: ${summary.players.join(', ')}`);
    console.log(`[seed] pending contractor invite for ${summary.challengeInvite.email}; token: ${summary.challengeInvite.token}`);
    if (summary.generatedPassword) {
      console.log(`[seed] LAB_PLAYER_PASSWORD was not set; generated player password: ${summary.generatedPassword}`);
    }
  } else {
    const row = await one<{ n: string }>(db, 'SELECT count(*) AS n FROM orgs');
    console.log(`[boot] existing database with ${row?.n} workspaces`);
  }

  const app = createApp({ db, config, slots });
  const server = app.listen(config.port, () => {
    console.log(`[boot] ${config.productName} listening on :${config.port}`);
  });
  const stop = () => {
    server.close(() => {
      void db.end().then(() => process.exit(0));
    });
  };
  process.on('SIGTERM', stop);
  process.on('SIGINT', stop);
}

main().catch((error) => {
  console.error('[boot] failed:', error instanceof Error ? error.message : error);
  process.exit(1);
});
