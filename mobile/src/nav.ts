export type RootStack = {
  Chats: undefined;
  ChatThread: { id: string; name: string; project: string };
  FinishProject: { slug: string };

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
