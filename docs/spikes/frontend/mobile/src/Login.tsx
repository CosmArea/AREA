import { useState } from "react";
import { Pressable, Text, TextInput, View, StyleSheet } from "react-native";
import { useTranslation } from "react-i18next";
import { useAreaLogin } from "./auth";
import { saveToken } from "./tokenStorage";

export function Login() {
  const { t, i18n } = useTranslation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [failed, setFailed] = useState(false);
  const [request, , promptAsync] = useAreaLogin();

  const onSubmit = async () => {
    const result = await promptAsync();
    if (result.type === "success") {
      // The code would be exchanged at the token endpoint here; the token then goes to secure storage.
      await saveToken(result.params.code ?? "");
    } else {
      setFailed(true);
    }
  };

  return (
    <View style={s.container}>
      <Text accessibilityRole="header" style={s.title}>{t("title")}</Text>
      <Pressable
        accessibilityRole="button"
        accessibilityLabel={`${t("language")}: ${t("switchTo")}`}
        onPress={() => i18n.changeLanguage(i18n.language === "en" ? "fr" : "en")}
        style={s.button}
      >
        <Text style={s.buttonText}>{t("switchTo")}</Text>
      </Pressable>
      <TextInput accessibilityLabel={t("email")} placeholder={t("email")} value={email} onChangeText={setEmail}
        keyboardType="email-address" autoComplete="username" autoCapitalize="none" style={s.input} />
      <TextInput accessibilityLabel={t("password")} placeholder={t("password")} value={password} onChangeText={setPassword}
        secureTextEntry autoComplete="current-password" style={s.input} />
      <Pressable accessibilityRole="button" accessibilityLabel={t("submit")} disabled={!request} onPress={onSubmit} style={s.button}>
        <Text style={s.buttonText}>{t("submit")}</Text>
      </Pressable>
      <Text role="alert" accessibilityLiveRegion="polite" style={s.error}>{failed ? t("error") : ""}</Text>
    </View>
  );
}

const s = StyleSheet.create({
  container: { flex: 1, padding: 24, paddingTop: 64, gap: 12, backgroundColor: "#fff" },
  title: { fontSize: 24, fontWeight: "bold", color: "#1a1a1a" },
  input: { borderWidth: 1, borderColor: "#555", borderRadius: 4, padding: 12, minHeight: 48 },
  button: { backgroundColor: "#0b4fa8", padding: 12, borderRadius: 4, minHeight: 48, justifyContent: "center", alignItems: "center" },
  buttonText: { color: "#fff", fontSize: 16 },
  error: { color: "#b00020" },
});
