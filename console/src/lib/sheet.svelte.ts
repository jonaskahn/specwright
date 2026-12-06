// Which action sheet is open: an item and the console action to run on it. The sheet asks the
// server for that action's form (/api/options) and runs it through the kit's own script.

class Sheet {
  key = $state<string | null>(null);
  action = $state<string | null>(null);

  open(key: string, action: string): void {
    this.key = key;
    this.action = action;
  }

  close(): void {
    this.key = null;
    this.action = null;
  }
}

export const sheet = new Sheet();
