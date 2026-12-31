import { savePreferences, useTheme } from "../pages/Account.jsx";
import Icon from "./icons.jsx";

export default function ThemeButton() {
  const theme = useTheme();
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button type="button" className="iconbutton themebutton" aria-label={`Switch to ${next} theme`} title={`Switch to ${next} theme`}
      onClick={() => savePreferences({ theme: next })}>
      <Icon name={theme === "dark" ? "sun" : "moon"} />
    </button>
  );
}
