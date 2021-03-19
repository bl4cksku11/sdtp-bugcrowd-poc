package main

import (
	"fmt"
	yaml "gopkg.in/yaml.v3"
	"os"
)

const listaccountsUsage string = `No command-specific arguments are available.

This command will retrieve the current list of users and their subscription
settings from the SDTP server and present them as a YAML document.

This command requires administrative privileges on the server.`

func listaccountsHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s listAccounts\n\n", os.Args[0])
	fmt.Printf("%s\n", listaccountsUsage)
	return nil
}

func listaccountsCommand(ignored interface{}, args []string) error {
	if len(args) != 0 {
		return fmt.Errorf("This command requires 0 arguments.")
	}

	sdtp := SDTP()

	acctlist, err := sdtp.ListAccounts()

	if err != nil {
		return fmt.Errorf("Error fetching accounts from server: %s\n", err)
	}

	// Add in any subscriptions for each user
	for i, _ := range acctlist {
		acctlist[i].Subscription, err = sdtp.GetSubscriptions(acctlist[i].Username)

		if err != nil {
			return fmt.Errorf("Error fetching subscriptions for user '%s': %s\n", acctlist[i].Username, err)
		}
	}

	buf, err := yaml.Marshal(acctlist)
	if err != nil {
		return fmt.Errorf("Error marshaling account list: %s", err)
	}

	fmt.Print(string(buf))

	return nil
}
