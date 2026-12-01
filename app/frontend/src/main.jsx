import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import { AuthProvider } from "./auth/AuthContext.jsx";
import { FeaturesProvider } from "./context/FeaturesContext.jsx";
import { ThemeProvider } from "./context/ThemeContext.jsx";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter>
      <ThemeProvider>
        <FeaturesProvider>
          <AuthProvider>
            <App />
          </AuthProvider>
        </FeaturesProvider>
      </ThemeProvider>
    </BrowserRouter>
  </React.StrictMode>
);
