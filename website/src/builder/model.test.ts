import { describe, expect, it } from 'vitest';
import demoText from '../../../docs/examples/github-issue-to-telegram.awkfl?raw';
import statusText from '../../../docs/examples/notify-on-status.awkfl?raw';
import {
  conditionExpression,
  fromAwkfl,
  messageExpression,
  newCondition,
  readCondition,
  readMessage,
  toAwkfl,
  type Model,
} from './model';

// The model without its generated uids, to compare two reads.
const plain = (model: Model): unknown =>
  JSON.parse(JSON.stringify(model, (key, value: unknown) => (key === 'uid' ? undefined : value)));

describe('builder model', () => {
  it('reads the demo workflow: trigger, condition and one message and reaction per branch', () => {
    const model = fromAwkfl(JSON.parse(demoText));
    expect(model.trigger.type).toBe('github.issue_opened');
    expect(model.steps).toEqual([]);
    expect(model.condition).toMatchObject({
      mode: 'simple',
      key: 'labels',
      operator: 'in',
      value: 'bug',
    });
    expect(model.condition?.then.map((step) => step.kind)).toEqual(['message', 'reaction']);
    expect(model.condition?.then[0]).toMatchObject({
      template: 'Bug #{{number}}: {{title}} {{url}}',
    });
    expect(model.condition?.otherwise[1]).toMatchObject({
      type: 'telegram.send_message',
      config: { chat_id: 123456789 },
    });
  });

  it('writes back what it reads, for every example', () => {
    for (const text of [demoText, statusText]) {
      const model = fromAwkfl(JSON.parse(text));
      expect(plain(fromAwkfl(toAwkfl(model).definition))).toEqual(plain(model));
    }
  });

  it('names the nodes after their place and remembers which step they come from', () => {
    const model: Model = {
      trigger: { type: 'timer.daily_at', config: { time: '08:00' } },
      steps: [{ uid: 'a', kind: 'reaction', type: 'open_meteo.weather_forecast', config: {} }],
      condition: {
        ...newCondition(),
        key: 'rain_probability',
        operator: '>',
        value: '50',
        then: [{ uid: 'b', kind: 'message', template: 'Take an umbrella' }],
      },
    };
    const { definition, owners } = toAwkfl(model);
    expect(definition.nodes.map((node) => node.id)).toEqual([
      'start',
      'step_1',
      'condition',
      'true_1',
      'end_true',
      'end_false',
    ]);
    expect(definition.nodes[2]).toMatchObject({
      condition: 'input.rain_probability > 50',
      next_true: 'true_1',
      next_false: 'end_false',
    });
    expect(owners).toMatchObject({ start: 'trigger', step_1: 'a', true_1: 'b' });
  });

  it('turns a message into JSONata and back', () => {
    const expression = messageExpression('New "issue" #{{number}}: {{ title }}');
    expect(expression).toBe('{"text": "New \\"issue\\" #" & input.number & ": " & input.title}');
    expect(readMessage(expression)).toBe('New "issue" #{{number}}: {{title}}');
    expect(readMessage("{'text': input.title}")).toBe('{{title}}');
    expect(readMessage('{"text": $uppercase(input.title)}')).toBeUndefined();
    expect(readMessage('{"text": "a", "chat": 1}')).toBeUndefined();
  });

  it('reads the conditions the simple mode writes, and opens the others in advanced mode', () => {
    for (const [operator, value] of [
      ['=', 'opened'],
      ['!=', '3'],
      ['>', '20.5'],
      ['<', '-4'],
      ['contains', 'urgent'],
      ['in', 'bug'],
    ] as const) {
      const condition = { ...newCondition(), key: 'k', operator, value };
      expect(readCondition(conditionExpression(condition))).toMatchObject({
        mode: 'simple',
        key: 'k',
        operator,
        value,
      });
    }
    expect(readCondition('input.a = 1 and input.b = 2')).toMatchObject({ mode: 'advanced' });
  });

  it('refuses a document with no start or two conditions', () => {
    expect(() => fromAwkfl({ nodes: [] })).toThrow('no start node');
    expect(() =>
      fromAwkfl({
        nodes: [
          { id: 's', type: 'control', control: 'start', 'event-type': 'x', next: 'a' },
          {
            id: 'a',
            type: 'control',
            control: 'if',
            condition: 'true',
            next_true: 'b',
            next_false: 'e',
          },
          {
            id: 'b',
            type: 'control',
            control: 'if',
            condition: 'true',
            next_true: 'e',
            next_false: 'e',
          },
          { id: 'e', type: 'control', control: 'end' },
        ],
      }),
    ).toThrow('more than one condition');
  });
});
