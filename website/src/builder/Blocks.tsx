import {
  ActionIcon,
  Button,
  Group,
  Menu,
  SegmentedControl,
  Select,
  Stack,
  Text,
  Textarea,
  TextInput,
} from '@mantine/core';
import { useRef, type CSSProperties, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import type { About, Connection, NodeType } from '../api';
import { serviceOf, ServiceMark } from '../catalog';
import { Icon } from '../components/Icon';
import classes from './Builder.module.css';
import { ConfigForm } from './ConfigForm';
import { NodePicker } from './NodePicker';
import {
  conditionExpression,
  readCondition,
  uid,
  type Condition,
  type Keys,
  type Operator,
  type Step,
} from './model';

// The simple fields of a read condition, when it could be read.
const pick = (read: Condition) =>
  read.mode === 'simple' ? { key: read.key, operator: read.operator, value: read.value } : {};

export interface Catalog {
  about: About;
  connections: Connection[] | undefined;
}

export function findNode(about: About, type: string): NodeType | undefined {
  const service = serviceOf(about, type);
  return [...(service?.actions ?? []), ...(service?.reactions ?? [])].find(
    (node) => node.type === type,
  );
}

// One stop of the route: a label, the service's color band, and what to set.
export function Block({
  label,
  color,
  title,
  mark,
  onRemove,
  error,
  children,
}: {
  label: string;
  color?: string;
  title: ReactNode;
  mark?: ReactNode;
  onRemove?: () => void;
  error?: string;
  children?: ReactNode;
}) {
  const { t } = useTranslation();
  return (
    <section
      className="panel card"
      data-failed={error ? true : undefined}
      style={{ '--service': color } as CSSProperties}
    >
      <Group className="card-band" justify="space-between" wrap="nowrap">
        <Group gap="sm" wrap="nowrap" miw={0}>
          {mark}
          <Stack gap={0} miw={0}>
            <span className="label">{label}</span>
            <Text fw={700} truncate>
              {title}
            </Text>
          </Stack>
        </Group>
        {onRemove && (
          <ActionIcon
            variant="subtle"
            color="gray"
            onClick={onRemove}
            aria-label={t('builder.remove', { name: typeof title === 'string' ? title : label })}
          >
            <Icon name="trash-can-outline" size={18} />
          </ActionIcon>
        )}
      </Group>
      <Stack p="lg" gap="md">
        {error && (
          <Text c="var(--area-failed)" fw={600} role="alert">
            {error}
          </Text>
        )}
        {children}
      </Stack>
    </section>
  );
}

// The vertical line between two stops.
export function Link() {
  return (
    <div className={classes.link} aria-hidden="true">
      <Icon name="arrow-down" size={18} />
    </div>
  );
}

// Inserts {{key}} where the cursor is.
function MessageEditor({
  template,
  keys,
  onChange,
}: {
  template: string;
  keys: Keys;
  onChange: (template: string) => void;
}) {
  const { t } = useTranslation();
  const area = useRef<HTMLTextAreaElement>(null);
  const insert = (key: string) => {
    const field = area.current;
    const at = field?.selectionStart ?? template.length;
    const end = field?.selectionEnd ?? at;
    const chip = `{{${key}}}`;
    onChange(template.slice(0, at) + chip + template.slice(end));
    requestAnimationFrame(() => {
      field?.focus();
      field?.setSelectionRange(at + chip.length, at + chip.length);
    });
  };
  return (
    <Stack gap="xs">
      <Textarea
        ref={area}
        label={t('builder.messageLabel')}
        description={t('builder.messageHint')}
        autosize
        minRows={2}
        value={template}
        onChange={(event) => onChange(event.currentTarget.value)}
      />
      {keys && keys.length > 0 && (
        <Group gap={6} aria-label={t('builder.insert')}>
          <Text size="sm" c="dimmed">
            {t('builder.insert')}
          </Text>
          {keys.map((key) => (
            <Button key={key} size="compact-sm" variant="light" onClick={() => insert(key)}>
              {key}
            </Button>
          ))}
        </Group>
      )}
    </Stack>
  );
}

export function StepBlock({
  step,
  keys,
  catalog,
  missing,
  error,
  onChange,
  onRemove,
}: {
  step: Step;
  keys: Keys;
  catalog: Catalog;
  missing: string[];
  error?: string;
  onChange: (step: Step) => void;
  onRemove: () => void;
}) {
  const { t } = useTranslation();
  const { about } = catalog;

  if (step.kind === 'message')
    return (
      <Block
        label={t('builder.then')}
        title={t('builder.message')}
        mark={<ServiceMark service={undefined} size={32} icon="message-text-outline" />}
        onRemove={onRemove}
        error={error}
      >
        <MessageEditor
          template={step.template}
          keys={keys}
          onChange={(template) => onChange({ ...step, template })}
        />
      </Block>
    );

  if (step.kind === 'transform')
    return (
      <Block
        label={t('builder.then')}
        title={t('builder.transform')}
        mark={<ServiceMark service={undefined} size={32} icon="code-braces" />}
        onRemove={onRemove}
        error={error}
      >
        <Textarea
          label={t('builder.jsonata')}
          description={keys ? t('builder.keys', { keys: keys.join(', ') }) : undefined}
          autosize
          minRows={2}
          classNames={{ input: classes.code }}
          value={step.expression}
          onChange={(event) => onChange({ ...step, expression: event.currentTarget.value })}
        />
      </Block>
    );

  const service = serviceOf(about, step.type);
  const node = step.type ? findNode(about, step.type) : undefined;
  return (
    <Block
      label={t('builder.then')}
      color={service?.color}
      title={node ? node.name : t('builder.pickReaction')}
      mark={node && <ServiceMark service={service} size={32} />}
      onRemove={onRemove}
      error={error}
    >
      {node ? (
        <>
          <Group justify="space-between" wrap="nowrap" align="flex-start">
            <Text size="sm" c="dimmed">
              {node.description}
            </Text>
            <Button
              variant="subtle"
              size="xs"
              onClick={() => onChange({ ...step, type: '', config: {} })}
            >
              {t('builder.change')}
            </Button>
          </Group>
          <ConfigForm
            schema={node.config}
            config={step.config}
            missing={missing}
            onChange={(config) => onChange({ ...step, config })}
          />
        </>
      ) : (
        <NodePicker
          about={about}
          connections={catalog.connections}
          side="reactions"
          onPick={(type) => onChange({ ...step, type, config: {} })}
        />
      )}
    </Block>
  );
}

// The menu under a list of steps: what can come next.
export function AddStep({
  onAdd,
  onCondition,
}: {
  onAdd: (step: Step) => void;
  onCondition?: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Menu position="bottom-start" withinPortal>
      <Menu.Target>
        <Button
          variant="light"
          leftSection={<Icon name="plus" size={18} />}
          className={classes.add}
        >
          {t('builder.addStep')}
        </Button>
      </Menu.Target>
      <Menu.Dropdown>
        <Menu.Item
          leftSection={<Icon name="lightning-bolt-outline" size={18} />}
          onClick={() => onAdd({ uid: uid(), kind: 'reaction', type: '', config: {} })}
        >
          {t('builder.addReaction')}
        </Menu.Item>
        <Menu.Item
          leftSection={<Icon name="message-text-outline" size={18} />}
          onClick={() => onAdd({ uid: uid(), kind: 'message', template: '' })}
        >
          {t('builder.addMessage')}
        </Menu.Item>
        {onCondition && (
          <Menu.Item leftSection={<Icon name="call-split" size={18} />} onClick={onCondition}>
            {t('builder.addCondition')}
          </Menu.Item>
        )}
        <Menu.Label>{t('builder.advanced')}</Menu.Label>
        <Menu.Item
          leftSection={<Icon name="code-braces" size={18} />}
          onClick={() => onAdd({ uid: uid(), kind: 'transform', expression: 'input' })}
        >
          {t('builder.addTransform')}
        </Menu.Item>
      </Menu.Dropdown>
    </Menu>
  );
}

const OPERATORS: Operator[] = ['=', '!=', 'contains', 'in', '>', '<'];

export function ConditionBlock({
  condition,
  keys,
  error,
  missing,
  onChange,
  onRemove,
}: {
  condition: Condition;
  keys: Keys;
  error?: string;
  missing: boolean;
  onChange: (condition: Condition) => void;
  onRemove: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Block
      label={t('builder.if')}
      title={t('builder.condition')}
      mark={<ServiceMark service={undefined} size={32} icon="call-split" />}
      onRemove={onRemove}
      error={error}
    >
      <SegmentedControl
        aria-label={t('builder.conditionMode')}
        value={condition.mode}
        onChange={(mode) =>
          onChange(
            mode === 'advanced'
              ? { ...condition, mode, expression: conditionExpression(condition) }
              : // Back to simple: read the expression when it has the simple shape.
                { ...condition, ...pick(readCondition(condition.expression)), mode: 'simple' },
          )
        }
        data={[
          { value: 'simple', label: t('builder.simple') },
          { value: 'advanced', label: t('builder.jsonata') },
        ]}
        style={{ alignSelf: 'flex-start' }}
      />
      {condition.mode === 'simple' ? (
        <Group grow align="flex-start" wrap="wrap">
          {keys ? (
            <Select
              label={t('builder.key')}
              required
              allowDeselect={false}
              error={missing && !condition.key ? t('builder.required') : undefined}
              data={keys}
              value={condition.key || null}
              onChange={(key) => onChange({ ...condition, key: key ?? '' })}
            />
          ) : (
            <TextInput
              label={t('builder.key')}
              required
              error={missing && !condition.key ? t('builder.required') : undefined}
              value={condition.key}
              onChange={(event) => onChange({ ...condition, key: event.currentTarget.value })}
            />
          )}
          <Select
            label={t('builder.operator')}
            allowDeselect={false}
            data={OPERATORS.map((operator) => ({
              value: operator,
              label: t(`builder.operators.${operator}`),
            }))}
            value={condition.operator}
            onChange={(operator) => onChange({ ...condition, operator: operator as Operator })}
          />
          <TextInput
            label={t('builder.value')}
            value={condition.value}
            onChange={(event) => onChange({ ...condition, value: event.currentTarget.value })}
          />
        </Group>
      ) : (
        <Textarea
          label={t('builder.jsonata')}
          description={keys ? t('builder.keys', { keys: keys.join(', ') }) : undefined}
          autosize
          minRows={2}
          classNames={{ input: classes.code }}
          error={missing && !condition.expression.trim() ? t('builder.required') : undefined}
          value={condition.expression}
          onChange={(event) => onChange({ ...condition, expression: event.currentTarget.value })}
        />
      )}
    </Block>
  );
}
