import "./src/i18n";
import * as WebBrowser from "expo-web-browser";
import { Login } from "./src/Login";

WebBrowser.maybeCompleteAuthSession();

export default function App() {
  return <Login />;
}
