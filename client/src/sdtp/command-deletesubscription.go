package main

import (
	"fmt"
	"net/http"
	"os"
)

const deletesubscriptionUsage string = `Where each uuid is a single subscription ID from the server.

No command-specific arguments are available.

This command will delete the specified subscriptions from the SDTP server if
they exist.

This command requires administrative privileges on the server.`

func deletesubscriptionHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s deleteSubscription uuid [uuid ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", deletesubscriptionUsage)
	return nil
}

func deletesubscriptionCommand(ignored interface{}, args []string) error {
	if len(args) < 1 {
		return fmt.Errorf("Must provide one or more subscriptions to delete")
	}

	sdtp := SDTP()

	for _, sid := range args {
		if config.Dryrun {
			fmt.Printf("Dry-run: delete subscription %s\n", sid)
			continue
		}

		err, status := sdtp.DeleteSubscription(sid)
		if err != nil {
			switch status {
				case http.StatusUnauthorized:
					return fmt.Errorf("Cannot delete subscription '%s': Invalid or no credentials provided", sid)

				case http.StatusForbidden:
					return fmt.Errorf("Cannot delete subscription '%s': Admin credentials not provided", sid)

				default:
					return fmt.Errorf("Cannot delete subscription '%s': %s", sid, err)
			}
		}

		if config.Verbose {
			fmt.Printf("Deleted subscription %s\n", sid)
		}
	}

	return nil
}
