import { useTranslation } from 'react-i18next';

export function WorkflowsPage() {
  const { t } = useTranslation();

  return <h1 className="text-3xl font-semibold">{t('navigation.workflows')}</h1>;
}
