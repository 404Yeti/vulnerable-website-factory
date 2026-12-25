import { PoolClient } from 'pg';

/**
 * The challenge-specific part of the seed. Profile authors edit this file: who the player is,
 * and where the per-run flag lives. Everything else in the seed is generic scenery.
 */

export interface PlayerSpec {
  orgSlug: string;
  name: string;
  email: string;
  title: string;
  role: 'owner' | 'admin' | 'approver' | 'requester' | 'auditor';
  departmentCode: string;
}

export const PLAYERS: PlayerSpec[] = [
  {
    orgSlug: 'halden-industrial',
    name: 'Jordan Reyes',
    email: 'jordan.reyes@halden-industrial.com',
    title: 'Process engineer',
    role: 'requester',
    departmentCode: 'ENG',
  },
  {
    orgSlug: 'corvid-freight',
    name: 'Sam Ortega',
    email: 'sam.ortega@corvidfreight.com',
    title: 'Dispatch lead',
    role: 'requester',
    departmentCode: 'FLT',
  },
];

export interface SeedContext {
  orgs: Map<string, { id: string; departments: Map<string, string>; members: Map<string, { id: string; role: string; departmentCode: string | null }> }>;
  nextNumber(orgSlug: string): string;
  at(daysAgo: number, hour?: number): Date;
}

/**
 * Default placement: a confidential Legal request in the player's own workspace. In the secure
 * baseline only Halden owners and admins can read it, so a player who reaches it has broken an
 * authorization boundary.
 */
export async function placeFlag(client: PoolClient, ctx: SeedContext, flag: string): Promise<void> {
  const org = ctx.orgs.get('halden-industrial')!;
  const counsel = [...org.members.entries()].find(([, m]) => m.departmentCode === 'LEG')?.[1];
  if (!counsel) throw new Error('seed: no Legal member to own the flag request');
  const created = ctx.at(9, 10);
  const row = await client.query<{ id: string }>(
    `INSERT INTO requests (org_id, number, title, description, requester_id, department_id, category, amount_cents,
                           needed_by, status, confidential, created_at, updated_at, submitted_at)
     VALUES ($1, $2, $3, $4, $5, $6, 'Professional services', 8750000, $7::date, 'submitted', true, $8, $8, $8)
     RETURNING id`,
    [
      org.id,
      ctx.nextNumber('halden-industrial'),
      'Outside counsel retainer — Project Larkspur',
      `Retainer for outside counsel on the Larkspur acquisition. Keep distribution to the deal team.\n\nMatter reference: ${flag}`,
      counsel.id,
      org.departments.get('LEG'),
      new Date(created.getTime() + 30 * 86_400_000).toISOString().slice(0, 10),
      created,
    ],
  );
  await client.query(
    'INSERT INTO request_lines (request_id, position, description, quantity, unit_cents) VALUES ($1, 1, $2, 1, 8750000)',
    [row.rows[0].id, 'Retainer — phase one due diligence'],
  );
}
