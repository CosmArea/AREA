import { NumberInput, Select, SimpleGrid, Switch, TextInput } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import type { Config } from './model';

// A field of a node's config, as the server's JSON Schema (pydantic) describes it.
interface Field {
  type?: string;
  title?: string;
  enum?: string[];
  format?: string;
  default?: unknown;
  minimum?: number;
  maximum?: number;
  anyOf?: Field[];
}

interface Schema {
  properties?: Record<string, Field>;
  required?: string[];
}

// An optional field is anyOf [the type, null]: keep the type.
function resolve(field: Field): Field {
  const typed = field.anyOf?.find((option) => option.type !== 'null');
  return typed ? { ...typed, title: field.title, default: field.default } : field;
}

export function fieldsOf(schema: unknown): [string, Field, boolean][] {
  const { properties = {}, required = [] } = (schema ?? {}) as Schema;
  return Object.entries(properties).map(([name, field]) => [
    name,
    resolve(field),
    required.includes(name),
  ]);
}

// The required fields left empty.
export function missingFields(schema: unknown, config: Config): string[] {
  return fieldsOf(schema)
    .filter(([name, , required]) => required && (config[name] === undefined || config[name] === ''))
    .map(([name]) => name);
}

export function ConfigForm({
  schema,
  config,
  onChange,
  missing,
}: {
  schema: unknown;
  config: Config;
  onChange: (config: Config) => void;
  missing: string[];
}) {
  const { t } = useTranslation();
  const fields = fieldsOf(schema);
  if (fields.length === 0) return null;

  // An empty field is left out, so the server applies its default.
  const set = (name: string, value: unknown) => {
    const next = { ...config };
    if (value === '' || value === undefined || value === null) delete next[name];
    else next[name] = value;
    onChange(next);
  };

  return (
    <SimpleGrid cols={{ base: 1, sm: 2 }} spacing="md" verticalSpacing="sm">
      {fields.map(([name, field, required]) => {
        const label = t(`config.${name}`, { defaultValue: field.title ?? name });
        const error = missing.includes(name) ? t('builder.required') : undefined;
        const value = config[name];
        const placeholder =
          field.default !== undefined && field.default !== null ? String(field.default) : undefined;
        if (field.type === 'boolean')
          return (
            <Switch
              key={name}
              mt="lg"
              label={label}
              checked={(value ?? field.default ?? false) as boolean}
              onChange={(event) => set(name, event.currentTarget.checked)}
            />
          );
        if (field.enum)
          return (
            <Select
              key={name}
              label={label}
              required={required}
              error={error}
              allowDeselect={false}
              value={(value ?? field.default ?? null) as string | null}
              onChange={(choice) => set(name, choice)}
              data={field.enum.map((option) => ({
                value: option,
                label: t(`config.values.${option}`, { defaultValue: option }),
              }))}
            />
          );
        if (field.type === 'integer' || field.type === 'number')
          return (
            <NumberInput
              key={name}
              label={label}
              required={required}
              error={error}
              placeholder={placeholder}
              allowDecimal={field.type === 'number'}
              min={field.minimum}
              max={field.maximum}
              value={(value as number | undefined) ?? ''}
              onChange={(number) => set(name, typeof number === 'number' ? number : undefined)}
            />
          );
        return (
          <TextInput
            key={name}
            label={label}
            required={required}
            error={error}
            type={field.format === 'time' ? 'time' : 'text'}
            placeholder={placeholder}
            value={(value as string | undefined) ?? ''}
            onChange={(event) => set(name, event.currentTarget.value)}
          />
        );
      })}
    </SimpleGrid>
  );
}
