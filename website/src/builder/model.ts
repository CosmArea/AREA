// The builder's model of a workflow, and its conversion to and from the .awkfl document the server
// stores. The engine runs a chain of nodes from the trigger, with at most one condition that splits it
// into two branches that never merge again: the model has exactly that shape, so every workflow the
// server accepts reads back without loss.

import type { AwkflNode } from '../api';

export type Config = Record<string, unknown>;

export type Step =
  | { uid: string; kind: 'reaction'; type: string; config: Config }
  // Classic mode: a text with {{key}} placeholders, saved as a transform publishing {"text": ...}.
  | { uid: string; kind: 'message'; template: string }
  // Advanced mode: any JSONata expression.
  | { uid: string; kind: 'transform'; expression: string };

export type Operator = '=' | '!=' | '>' | '<' | 'contains' | 'in';

export interface Condition {
  mode: 'simple' | 'advanced';
  key: string;
  operator: Operator;
  value: string;
  expression: string; // used in advanced mode
  then: Step[];
  otherwise: Step[];
}

export interface Model {
  trigger: { type: string; config: Config };
  steps: Step[]; // run before the condition, or alone when there is none
  condition: Condition | null;
}

let counter = 0;
export const uid = () => `s${++counter}`;

export const emptyModel = (): Model => ({
  trigger: { type: '', config: {} },
  steps: [],
  condition: null,
});

export const newCondition = (): Condition => ({
  mode: 'simple',
  key: '',
  operator: '=',
  value: '',
  expression: '',
  then: [],
  otherwise: [],
});

// JSONata literals: strings as JSON strings, numbers and booleans as they are.
function literal(value: string, numeric: boolean): string {
  if (/^-?\d+(\.\d+)?$/.test(value.trim())) return value.trim();
  if (!numeric && (value === 'true' || value === 'false')) return value;
  return JSON.stringify(value);
}

export function conditionExpression(condition: Condition): string {
  if (condition.mode === 'advanced') return condition.expression;
  const path = `input.${condition.key}`;
  switch (condition.operator) {
    case 'contains':
      return `$contains($string(${path}), ${JSON.stringify(condition.value)})`;
    case 'in':
      return `${literal(condition.value, false)} in ${path}`;
    case '>':
    case '<':
      return `${path} ${condition.operator} ${literal(condition.value, true)}`;
    default:
      return `${path} ${condition.operator} ${literal(condition.value, false)}`;
  }
}

// A string, number or boolean literal back to the text typed in the form.
function readLiteral(text: string): string | undefined {
  const value = text.trim();
  if (/^-?\d+(\.\d+)?$/.test(value) || value === 'true' || value === 'false') return value;
  if (value.startsWith('"')) {
    try {
      const parsed: unknown = JSON.parse(value);
      return typeof parsed === 'string' ? parsed : undefined;
    } catch {
      return undefined;
    }
  }
  const single = /^'((?:[^'\\]|\\.)*)'$/.exec(value);
  return single ? single[1].replace(/\\(.)/g, '$1') : undefined;
}

const KEY = '([A-Za-z_][A-Za-z0-9_]*)';
const LIT = '("(?:[^"\\\\]|\\\\.)*"|\'(?:[^\'\\\\]|\\\\.)*\'|-?\\d+(?:\\.\\d+)?|true|false)';

// Reads an expression the simple mode wrote (or one shaped the same); anything else opens in advanced.
export function readCondition(expression: string): Condition {
  const simple = readSimple(expression);
  // The advanced tab then shows the expression as the simple mode writes it.
  return simple
    ? { ...simple, expression: conditionExpression(simple) }
    : { ...newCondition(), mode: 'advanced', expression };
}

function readSimple(expression: string): Condition | undefined {
  const condition = newCondition();
  const text = expression.trim();
  let match = new RegExp(`^input\\.${KEY}\\s*(=|!=|>|<)\\s*${LIT}$`).exec(text);
  if (match && readLiteral(match[3]) !== undefined)
    return {
      ...condition,
      key: match[1],
      operator: match[2] as Operator,
      value: readLiteral(match[3])!,
    };
  match = new RegExp(`^\\$contains\\(\\$string\\(input\\.${KEY}\\),\\s*${LIT}\\)$`).exec(text);
  if (match && readLiteral(match[2]) !== undefined)
    return { ...condition, key: match[1], operator: 'contains', value: readLiteral(match[2])! };
  match = new RegExp(`^${LIT}\\s+in\\s+input\\.${KEY}$`).exec(text);
  if (match && readLiteral(match[1]) !== undefined)
    return { ...condition, key: match[2], operator: 'in', value: readLiteral(match[1])! };
  return undefined;
}

// "Bug #{{number}}: {{title}}" -> {"text": "Bug #" & input.number & ": " & input.title}
export function messageExpression(template: string): string {
  const parts: string[] = [];
  let last = 0;
  for (const match of template.matchAll(/\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}/g)) {
    if (match.index > last) parts.push(JSON.stringify(template.slice(last, match.index)));
    parts.push(`input.${match[1]}`);
    last = match.index + match[0].length;
  }
  if (last < template.length || parts.length === 0)
    parts.push(JSON.stringify(template.slice(last)));
  return `{"text": ${parts.join(' & ')}}`;
}

// The reverse, for a transform that only builds {"text": ...} from literals and input keys.
export function readMessage(expression: string): string | undefined {
  const body = /^\{\s*("text"|'text')\s*:\s*([\s\S]*)\}$/.exec(expression.trim())?.[2].trim();
  if (body === undefined) return undefined;
  const pattern = new RegExp(`^(?:${LIT}|input\\.${KEY})\\s*(?:&\\s*|$)`);
  let rest = body;
  let template = '';
  while (rest) {
    const match = pattern.exec(rest);
    if (!match) return undefined;
    if (match[2]) template += `{{${match[2]}}}`;
    else {
      const text = readLiteral(match[1]);
      if (text === undefined || /^(-?\d|true|false)/.test(match[1])) return undefined;
      template += text;
    }
    rest = rest.slice(match[0].length);
  }
  return template;
}

function stepNode(step: Step, id: string, next: string): AwkflNode {
  if (step.kind === 'reaction')
    return { id, type: 'reaction', 'reaction-type': step.type, config: step.config, next };
  const transform = step.kind === 'message' ? messageExpression(step.template) : step.expression;
  return { id, type: 'transform', transform, next };
}

export interface Saved {
  definition: { workflow: Record<string, unknown>; nodes: AwkflNode[] };
  // Which step each node id comes from, to show the server's errors where they belong.
  owners: Record<string, string>;
}

// Node ids say where a node sits (step_1, true_2, end_false...), so the server's errors name it.
export function toAwkfl(model: Model, workflow: Record<string, unknown> = {}): Saved {
  const nodes: AwkflNode[] = [];
  const owners: Record<string, string> = { start: 'trigger' };
  const chain = (steps: Step[], prefix: string, after: string): string => {
    const ids = steps.map((_, index) => `${prefix}_${index + 1}`);
    steps.forEach((step, index) => {
      owners[ids[index]] = step.uid;
      nodes.push(stepNode(step, ids[index], ids[index + 1] ?? after));
    });
    return ids[0] ?? after;
  };
  const start: AwkflNode = {
    id: 'start',
    type: 'control',
    control: 'start',
    'event-type': model.trigger.type,
    config: model.trigger.config,
  };
  nodes.push(start);
  const { condition } = model;
  if (condition) {
    owners.condition = 'condition';
    const branch = { id: 'condition', type: 'control', control: 'if' } as AwkflNode;
    start.next = chain(model.steps, 'step', 'condition');
    nodes.push(branch);
    branch.condition = conditionExpression(condition);
    branch.next_true = chain(condition.then, 'true', 'end_true');
    branch.next_false = chain(condition.otherwise, 'false', 'end_false');
    nodes.push({ id: 'end_true', type: 'control', control: 'end' });
    nodes.push({ id: 'end_false', type: 'control', control: 'end' });
  } else {
    start.next = chain(model.steps, 'step', 'end');
    nodes.push({ id: 'end', type: 'control', control: 'end' });
  }
  return { definition: { workflow, nodes }, owners };
}

function readStep(node: AwkflNode): Step {
  if (node.type === 'reaction')
    return {
      uid: uid(),
      kind: 'reaction',
      type: node['reaction-type'] ?? '',
      config: node.config ?? {},
    };
  const expression = node.transform ?? '';
  const template = readMessage(expression);
  return template === undefined
    ? { uid: uid(), kind: 'transform', expression }
    : { uid: uid(), kind: 'message', template };
}

// Follows the nodes from the start; throws on a document the server would refuse.
export function fromAwkfl(definition: { nodes?: AwkflNode[] }): Model {
  const byId = new Map((definition.nodes ?? []).map((node) => [node.id, node]));
  const start = [...byId.values()].find((node) => node.control === 'start');
  if (!start) throw new Error('no start node');

  const follow = (id: string | undefined, seen = new Set<string>()) => {
    const steps: Step[] = [];
    let node = id === undefined ? undefined : byId.get(id);
    while (node && node.control !== 'end' && node.control !== 'if') {
      if (seen.has(node.id)) throw new Error(`node '${node.id}' is reached twice`);
      seen.add(node.id);
      steps.push(readStep(node));
      node = node.next === undefined ? undefined : byId.get(node.next);
    }
    if (!node) throw new Error('a branch does not reach an end node');
    return { steps, stop: node };
  };

  const main = follow(start.next);
  const model: Model = {
    trigger: { type: start['event-type'] ?? '', config: start.config ?? {} },
    steps: main.steps,
    condition: null,
  };
  if (main.stop.control === 'if') {
    const then = follow(main.stop.next_true);
    const otherwise = follow(main.stop.next_false);
    if (then.stop.control === 'if' || otherwise.stop.control === 'if')
      throw new Error('more than one condition');
    model.condition = {
      ...readCondition(main.stop.condition ?? ''),
      then: then.steps,
      otherwise: otherwise.steps,
    };
  }
  return model;
}

// The keys a node hands to the next one: null when only known at run time.
export type Keys = string[] | null;

export function keysAfter(step: Step, keys: Keys, reactionKeys: (type: string) => Keys): Keys {
  if (step.kind === 'reaction') return reactionKeys(step.type);
  if (step.kind === 'message') return ['text'];
  return step.expression.trim() === 'input' ? keys : null;
}
