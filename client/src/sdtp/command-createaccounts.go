package main

import (
	"fmt"
	"io/ioutil"
	"gitlab.modaps.eosdis.nasa.gov/infrastructure/APS/containers/sdtp/client/src/sdtp/client"
	"os"
	yaml "gopkg.in/yaml.v3"
)

const createaccountsUsage string = `Where each filename YAML format document defining one or more accounts and
their subscriptions.

No command-specific arguments are available.

This command will add the specified users to the SDTP server with the roles and
subscriptions specified in the YAML file. Additional subscriptions can be added
later with the addSubscription command.

This command requires administrative privileges on the server.`

func createaccountsHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s createAccounts filename [filename ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", createaccountsUsage)
	return nil
}

func createaccountsCommand(ignored interface{}, args []string) error {
	var accounts []client.Account

	if len(args) < 1 {
		return fmt.Errorf("Account creation requires one or more account files")
	}

	for _, filepath := range args {
		var someaccounts []client.Account

		yamlfile, err := ioutil.ReadFile(filepath)
		if err != nil {
			return fmt.Errorf("Error reading file '%s': %s", filepath, err)
		}

		err = yaml.Unmarshal(yamlfile, &someaccounts)
		if err != nil {
			return fmt.Errorf("Error parsing file '%s': %s", filepath, err)
		}

		accounts = append(accounts, someaccounts...)
	}

	sdtp := SDTP()

	for _, acct := range accounts {
		if !config.Dryrun {
			sdtp.PutAccount(acct)

			if config.Verbose {
				fmt.Printf("Added '%s', Role: '%s'\n", acct.Username, acct.Role)
			}

			for _, subscr := range acct.Subscription {
				sdtp.PutSubscription(acct.Username, subscr.Tags)
			}
		} else {
			fmt.Printf("Dry-run: Add '%s', Role: '%s'\n", acct.Username, acct.Role)
		}
	}

	return nil
}
