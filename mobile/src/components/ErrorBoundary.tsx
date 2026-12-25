import { Component, ReactNode } from "react";
import { Text, View } from "react-native";
import { Btn } from "./ui";
import { C, T } from "../theme";

export class ErrorBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(error: unknown) { if (__DEV__) console.warn("UI crash:", error); }
  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <View style={{ flex: 1, backgroundColor: C.canvas, alignItems: "center", justifyContent: "center", padding: 28, gap: 12 }}>
        <Text style={T.h2}>Something went wrong</Text>
        <Text style={[T.small, { textAlign: "center" }]}>The app hit an unexpected problem. Your account and projects are safe.</Text>
        <View style={{ width: 200 }}><Btn title="Reload" onPress={() => this.setState({ failed: false })} /></View>
      </View>
    );
  }
}
