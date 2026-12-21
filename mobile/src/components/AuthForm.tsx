import { useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { KeyboardAvoidingView, ScrollView, StyleSheet, View } from 'react-native';
import { HelperText, TextInput } from 'react-native-paper';

// The scrolling page the account screens share.
export function AuthPage({ children }: { children: ReactNode }) {
  return (
    <KeyboardAvoidingView behavior="padding" style={styles.fill}>
      <ScrollView contentContainerStyle={styles.page} keyboardShouldPersistTaps="handled">
        {children}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

export function EmailField({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  const { t } = useTranslation();
  return (
    <TextInput
      mode="outlined"
      label={t('fields.email')}
      accessibilityLabel={t('fields.email')}
      value={value}
      onChangeText={onChange}
      autoCapitalize="none"
      autoComplete="email"
      keyboardType="email-address"
      textContentType="emailAddress"
    />
  );
}

export function PasswordField({
  value,
  onChange,
  onSubmit,
  isNew = false,
}: {
  value: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  isNew?: boolean;
}) {
  const { t } = useTranslation();
  const [shown, setShown] = useState(false);
  return (
    <TextInput
      mode="outlined"
      label={t('fields.password')}
      accessibilityLabel={t('fields.password')}
      value={value}
      onChangeText={onChange}
      secureTextEntry={!shown}
      autoCapitalize="none"
      autoComplete={isNew ? 'new-password' : 'current-password'}
      onSubmitEditing={onSubmit}
      right={
        <TextInput.Icon
          icon={shown ? 'eye-off' : 'eye'}
          onPress={() => setShown((value) => !value)}
          accessibilityLabel={t('fields.showPassword')}
        />
      }
    />
  );
}

export function FormError({ message }: { message: string | undefined }) {
  return (
    <View accessibilityLiveRegion="polite">
      <HelperText type="error" visible={!!message}>
        {message}
      </HelperText>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1 },
  page: { padding: 24, gap: 12, flexGrow: 1 },
});
