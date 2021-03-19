package main

import (
	"fmt"
	"net/http"
	"os"
)

const deleteaccountUsage string = `Where each username is a single account username on the server.

No command-specific arguments are available.

This command will delete the specified users and their subscriptions from the
SDTP server, if they exist.

This command requires administrative privileges on the server.`

func deleteaccountHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s deleteAccount username [username ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", deleteaccountUsage)
	return nil
}

func deleteaccountCommand(ignored interface{}, args []string) error {
	if len(args) < 1 {
		return fmt.Errorf("Must provide one or more usernames to delete")
	}

	sdtp := SDTP()

	for _, username := range args {
		if config.Dryrun {
			fmt.Printf("Dry-run: delete account %s\n", username)
			continue
		}

		err, status := sdtp.DeleteAccount(username)
		if err != nil {
			switch status {
				case http.StatusUnauthorized:
					return fmt.Errorf("Cannot delete account '%s': Invalid or no credentials provided", username)

				case http.StatusForbidden:
					return fmt.Errorf("Cannot delete account '%s': Admin credentials not provided", username)

				default:
					return fmt.Errorf("Cannot delete account '%s': %s", username, err)
			}
		}

		if config.Verbose {
			fmt.Printf("Deleted account %s\n", username)
		}
	}

	return nil
}
