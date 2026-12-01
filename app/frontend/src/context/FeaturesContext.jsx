import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../api/client.js";

const DEFAULT_FEATURES = {
  what_if_simulation: true,
  form_strength_simulation: true,
  csv_export: true,
  double_elimination: true,
};

const FeaturesContext = createContext({
  version: "0.4.0",
  release_channel: "stable",
  environment: "local",
  features: DEFAULT_FEATURES,
  backendOnline: true,
  refreshFeatures: async () => {},
});

export function FeaturesProvider({ children }) {
  const [state, setState] = useState({
    version: "0.4.0",
    release_channel: "stable",
    environment: "local",
    features: DEFAULT_FEATURES,
    backendOnline: true,
  });

  const refreshFeatures = useCallback(async () => {
    try {
      const data = await api.getFeatures();
      setState({
        version: data.version ?? "0.4.0",
        release_channel: data.release_channel ?? "stable",
        environment: data.environment ?? "local",
        features: { ...DEFAULT_FEATURES, ...(data.features ?? {}) },
        backendOnline: true,
      });
    } catch {
      setState((prev) => ({
        ...prev,
        backendOnline: false,
      }));
    }
  }, []);

  useEffect(() => {
    refreshFeatures();
  }, [refreshFeatures]);

  return (
    <FeaturesContext.Provider value={{ ...state, refreshFeatures }}>
      {children}
    </FeaturesContext.Provider>
  );
}

export const useFeatures = () => useContext(FeaturesContext);
