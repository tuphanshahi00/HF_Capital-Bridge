export type RootStack = {
  Main: undefined;
  Campaign: { slug: string; title?: string };
  Auth: { mode?: "login" | "register"; reason?: string };
  Verify: { email: string };
  Forgot: undefined;
  AccountSettings: undefined;
  NewProject: undefined;
  MyProjects: undefined;
};
export type Tabs = { Home: undefined; Discover: { category?: string } | undefined; Following: undefined; Inbox: undefined; Profile: undefined };
