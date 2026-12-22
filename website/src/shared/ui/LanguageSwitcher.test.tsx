import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { axe } from 'vitest-axe';
import en from '../../i18n/locales/en.json';
import fr from '../../i18n/locales/fr.json';
import { LanguageSwitcher } from './LanguageSwitcher';

const triggerName = new RegExp(`^(${en.language.label}|${fr.language.label}) :`);
const trigger = () => screen.getByRole('button', { name: triggerName });

describe('LanguageSwitcher', () => {
  it('names the current language for screen readers', () => {
    render(<LanguageSwitcher />);
    expect(trigger()).toHaveAccessibleName(`${en.language.label} : ${en.language.en}`);
    expect(trigger()).toHaveAttribute('aria-expanded', 'false');
  });

  it('switches to French from the list and updates <html lang>', async () => {
    render(<LanguageSwitcher />);
    await userEvent.click(trigger());
    await userEvent.click(screen.getByRole('button', { name: en.language.fr }));

    expect(document.documentElement.lang).toBe('fr');
    expect(trigger()).toHaveAccessibleName(`${fr.language.label} : ${fr.language.fr}`);
    expect(trigger()).toHaveAttribute('aria-expanded', 'false');
    expect(trigger()).toHaveFocus();
  });

  it('marks the current language and closes on Escape', async () => {
    render(<LanguageSwitcher />);
    await userEvent.click(trigger());
    expect(screen.getByRole('button', { name: en.language.en })).toHaveAttribute(
      'aria-current',
      'true',
    );

    await userEvent.keyboard('{Escape}');
    expect(screen.queryByRole('button', { name: en.language.fr })).not.toBeInTheDocument();
    expect(trigger()).toHaveFocus();
  });

  it('has no axe violations when open', async () => {
    const { container } = render(<LanguageSwitcher />);
    await userEvent.click(trigger());
    const results = await axe(container, { rules: { 'color-contrast': { enabled: false } } });
    expect(results).toHaveNoViolations();
  });
});
