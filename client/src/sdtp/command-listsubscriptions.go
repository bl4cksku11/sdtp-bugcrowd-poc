package main

import (
	"fmt"
	yaml "gopkg.in/yaml.v3"
	"os"
)

const listsubscriptionsUsage string = `Where username is a single account username on the server.

No command-specific arguments are available.

This command will retrieve the current list of subscriptions that the given user
has from the SDTP server and present them as a YAML document.

This command requires administrative privileges on the server.`

func listsubscriptionsHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s listSubscriptions username\n\n", os.Args[0])
	fmt.Printf("%s\n", listsubscriptionsUsage)
	return nil
}

func listsubscriptionsCommand(ignored interface{}, args []string) error {
	if len(args) != 1 {
		return fmt.Errorf("Must provide a username to list subscriptions from")
	}

	sdtp := SDTP()

	list, err := sdtp.GetSubscriptions(args[0])

	buf, err := yaml.Marshal(list)
	if err != nil {
		return fmt.Errorf("Error marshaling subscription list: %s", err)
	}

	fmt.Print(string(buf))

	return nil
}
