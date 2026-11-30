export = {
	testMatch: ["**/*.spec"],
	setupFiles: [script.Parent!.WaitForChild("jest.setup")],
};
