import { Alert, Button, Group, Stack, Switch, Text, TextInput } from '@mantine/core';
import { Fragment, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link as RouterLink, useNavigate, useParams } from 'react-router';
import { api, ApiError, send, type About, type Connection, type Workflow } from '../api';
import { serviceOf, ServiceMark } from '../catalog';
import {
  AddStep,
  Block,
  ConditionBlock,
  findNode,
  Link,
  StepBlock,
  type Catalog,
} from '../builder/Blocks';
import classes from '../builder/Builder.module.css';
import { ConfigForm, missingFields } from '../builder/ConfigForm';
import { NodePicker } from '../builder/NodePicker';
import {
  emptyModel,
  fromAwkfl,
  keysAfter,
  newCondition,
  toAwkfl,
  type Keys,
  type Model,
  type Step,
} from '../builder/model';
import { Failed, Loading, PageHeader } from '../components/PageHeader';
import { useApi } from '../useApi';
import { errorText } from './Login';

// What is missing before saving, by step uid ('trigger', 'condition' or a step's uid).
function problems(model: Model, about: About): Record<string, string[]> {
  const found: Record<string, string[]> = {};
  const add = (uid: string, missing: string[]) => missing.length && (found[uid] = missing);
  const trigger = findNode(about, model.trigger.type);
  add('trigger', trigger ? missingFields(trigger.config, model.trigger.config) : ['type']);
  const steps = [
    ...model.steps,
    ...(model.condition?.then ?? []),
    ...(model.condition?.otherwise ?? []),
  ];
  for (const step of steps) {
    if (step.kind !== 'reaction') continue;
    const node = findNode(about, step.type);
    add(step.uid, node ? missingFields(node.config, step.config) : ['type']);
  }
  const { condition } = model;
  if (condition && (condition.mode === 'simple' ? !condition.key : !condition.expression.trim()))
    add('condition', ['key']);
  return found;
}

// The server names the faulty node: "... node 'true_1' ...".
function blame(detail: string, owners: Record<string, string>): string | undefined {
  const id = /node '([^']+)'/.exec(detail)?.[1];
  return id ? owners[id] : undefined;
}

function Steps({
  steps,
  keys,
  catalog,
  missing,
  errors,
  onChange,
  onCondition,
}: {
  steps: Step[];
  keys: Keys;
  catalog: Catalog;
  missing: Record<string, string[]> | undefined;
  errors: Record<string, string>;
  onChange: (steps: Step[]) => void;
  onCondition?: () => void;
}) {
  const reactionKeys = (type: string) => findNode(catalog.about, type)?.published_keys ?? null;
  let current = keys;
  return (
    <>
      {steps.map((step, index) => {
        const before = current;
        current = keysAfter(step, current, reactionKeys);
        return (
          <Fragment key={step.uid}>
            <StepBlock
              step={step}
              keys={before}
              catalog={catalog}
              missing={missing?.[step.uid] ?? []}
              error={errors[step.uid]}
              onChange={(changed) =>
                onChange(steps.map((item, at) => (at === index ? changed : item)))
              }
              onRemove={() => onChange(steps.filter((_, at) => at !== index))}
            />
            <Link />
          </Fragment>
        );
      })}
      <AddStep onAdd={(step) => onChange([...steps, step])} onCondition={onCondition} />
    </>
  );
}

function Editor({ initial, about }: { initial?: Workflow; about: About }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const connections = useApi<Connection[]>('/services');
  const [name, setName] = useState(initial?.name ?? '');
  const [enabled, setEnabled] = useState(initial?.enabled ?? true);
  const [model, setModel] = useState<Model>(() =>
    initial ? fromAwkfl(initial.definition) : emptyModel(),
  );
  // Shown once the visitor tried to save, so a fresh form isn't covered in red.
  const [checked, setChecked] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [failure, setFailure] = useState<string | undefined>();
  const [busy, setBusy] = useState(false);

  const catalog = { about, connections: connections.data };
  const missing = checked ? problems(model, about) : undefined;
  const trigger = findNode(about, model.trigger.type);
  const triggerService = serviceOf(about, model.trigger.type);
  const reactionKeys = (type: string) => findNode(about, type)?.published_keys ?? null;
  const keysAtCondition = model.steps.reduce<Keys>(
    (keys, step) => keysAfter(step, keys, reactionKeys),
    trigger?.published_keys ?? null,
  );

  const save = async () => {
    setChecked(true);
    setErrors({});
    setFailure(undefined);
    if (!name.trim() || Object.keys(problems(model, about)).length > 0) return;
    const { definition, owners } = toAwkfl(model, initial?.definition.workflow ?? {});
    setBusy(true);
    try {
      const body = { name: name.trim(), enabled, definition };
      await api(
        initial ? `/workflows/${initial.id}` : '/workflows',
        send(initial ? 'PUT' : 'POST', body),
      );
      void navigate('/workflows');
    } catch (caught) {
      const message = errorText(caught, t);
      const owner = caught instanceof ApiError ? blame(caught.message, owners) : undefined;
      if (owner) setErrors({ [owner]: message });
      else setFailure(message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form
      noValidate
      onSubmit={(event) => {
        event.preventDefault();
        void save();
      }}
    >
      <PageHeader
        title={initial ? t('builder.editTitle') : t('builder.newTitle')}
        sub={t('builder.sub')}
        actions={
          <>
            <Button component={RouterLink} to="/workflows" variant="default">
              {t('actions.cancel')}
            </Button>
            <Button type="submit" loading={busy}>
              {t('builder.save')}
            </Button>
          </>
        }
      />
      <Stack gap={0} className={classes.route}>
        <Group align="flex-end" mb="lg" gap="lg">
          <TextInput
            label={t('builder.name')}
            placeholder={t('builder.namePlaceholder')}
            required
            maxLength={100}
            style={{ flex: 1, minWidth: '16rem' }}
            error={checked && !name.trim() ? t('builder.required') : undefined}
            value={name}
            onChange={(event) => setName(event.currentTarget.value)}
          />
          <Switch
            mb={8}
            label={enabled ? t('workflows.on') : t('workflows.off')}
            checked={enabled}
            onChange={(event) => setEnabled(event.currentTarget.checked)}
          />
        </Group>
        {failure && (
          <Alert color="red" variant="light" role="alert" mb="md">
            {failure}
          </Alert>
        )}

        <Block
          label={t('builder.when')}
          color={triggerService?.color}
          title={trigger ? trigger.name : t('builder.pickTrigger')}
          mark={trigger && <ServiceMark service={triggerService} size={32} />}
          error={
            errors.trigger ??
            (missing?.trigger?.includes('type') ? t('builder.pickFirst') : undefined)
          }
        >
          {trigger ? (
            <>
              <Group justify="space-between" wrap="nowrap" align="flex-start">
                <Text size="sm" c="dimmed">
                  {trigger.description}
                </Text>
                <Button
                  variant="subtle"
                  size="xs"
                  onClick={() => setModel({ ...model, trigger: { type: '', config: {} } })}
                >
                  {t('builder.change')}
                </Button>
              </Group>
              <ConfigForm
                schema={trigger.config}
                config={model.trigger.config}
                missing={missing?.trigger ?? []}
                onChange={(config) => setModel({ ...model, trigger: { ...model.trigger, config } })}
              />
            </>
          ) : (
            <NodePicker
              about={about}
              connections={connections.data}
              side="actions"
              onPick={(type) => setModel({ ...model, trigger: { type, config: {} } })}
            />
          )}
        </Block>
        <Link />

        <Steps
          steps={model.steps}
          keys={trigger?.published_keys ?? null}
          catalog={catalog}
          missing={missing}
          errors={errors}
          onChange={(steps) => setModel({ ...model, steps })}
          onCondition={
            model.condition ? undefined : () => setModel({ ...model, condition: newCondition() })
          }
        />

        {model.condition && (
          <>
            <Link />
            <ConditionBlock
              condition={model.condition}
              keys={keysAtCondition}
              error={errors.condition}
              missing={missing?.condition !== undefined}
              onChange={(condition) => setModel({ ...model, condition })}
              onRemove={() => setModel({ ...model, condition: null })}
            />
            <div className={classes.branches}>
              {(['then', 'otherwise'] as const).map((side) => (
                <section
                  key={side}
                  className={classes.branch}
                  aria-label={t(`builder.branch.${side}`)}
                >
                  <span className="label">{t(`builder.branch.${side}`)}</span>
                  <Steps
                    steps={model.condition![side]}
                    keys={keysAtCondition}
                    catalog={catalog}
                    missing={missing}
                    errors={errors}
                    onChange={(steps) =>
                      setModel({ ...model, condition: { ...model.condition!, [side]: steps } })
                    }
                  />
                </section>
              ))}
            </div>
          </>
        )}
      </Stack>
    </form>
  );
}

function readable(workflow: Workflow): boolean {
  try {
    fromAwkfl(workflow.definition);
    return true;
  } catch {
    return false;
  }
}

export function Builder() {
  const { id } = useParams();
  const { t } = useTranslation();
  const about = useApi<About>('/about.json');
  const [workflow, setWorkflow] = useState<Workflow | undefined>();
  const [error, setError] = useState<ApiError | undefined>();

  useEffect(() => {
    if (!id) return;
    api<Workflow>(`/workflows/${id}`).then(setWorkflow, (caught: ApiError) => setError(caught));
  }, [id]);

  const failed = about.error ?? error;
  if (failed)
    return (
      <>
        <PageHeader title={id ? t('builder.editTitle') : t('builder.newTitle')} />
        <Failed error={failed} onRetry={about.reload} />
      </>
    );
  if (!about.data || (id && !workflow)) return <Loading rows={5} />;
  if (workflow && !readable(workflow))
    return (
      <>
        <PageHeader title={workflow.name} />
        <Alert color="red" variant="light" role="alert">
          {t('builder.unreadable')}
        </Alert>
      </>
    );
  return <Editor key={workflow?.id ?? 'new'} initial={workflow} about={about.data} />;
}
