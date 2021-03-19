package main

import (
	"fmt"
	"net/http"
	"os"
	"gitlab.modaps.eosdis.nasa.gov/infrastructure/APS/containers/sdtp/client/src/sdtp/client"
)

const addaccountUsage string = `Where username is a single account username to add to the server.
Usernames are typically the DN value from a user's TLS certificate.

The role that the user will be given can be set with the following flag:
  --role roleName
    Where roleName is one of the following options: subscriber, provider, admin.
    If a role is not provided with this flag, the default is to add the user as
    a subscriber.

This command will add the specified user to the SDTP server with a given role.
The user will not have any subscriptions. These can be added with the
addSubscription command.

This command requires administrative privileges on the server.`

func addaccountHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s addAccount [--role roleName] username\n\n", os.Args[0])
	fmt.Printf("%s\n", addaccountUsage)
	return nil
}

func addaccountCommand(flags interface{}, args []string) error {
	addAccFlags := flags.(*AddAccountFlags)

	if len(args) > 1 {
		return fmt.Errorf("Can only create one account at a time with this command")
	} else if len(args) < 1 {
		return fmt.Errorf("Account creation requires a username (certificate DN)")
	} else if args[0] == "" {
		return fmt.Errorf("Account username cannot be blank")
	}

	if *addAccFlags.Role != "provider" && *addAccFlags.Role != "subscriber" && *addAccFlags.Role != "admin" {
		return fmt.Errorf("Invalid role: '%s'", addAccFlags.Role)
	}

	sdtp := SDTP()
	acct := client.Account {
		Username: args[0],
		Role: *addAccFlags.Role,
	}

	if !config.Dryrun {
		err, status := sdtp.PutAccount(acct)
		if err != nil {
			switch status {
				case http.StatusBadRequest:
					return fmt.Errorf("Cannot add user %s: User may already exist", acct.Username)

				case http.StatusUnauthorized:
					return fmt.Errorf("Cannot add user %s: Invalid or no credentials provided", acct.Username)

				case http.StatusForbidden:
					return fmt.Errorf("Cannot add user %s: Admin credentials not provided", acct.Username)

				default:
					return fmt.Errorf("Cannot add account: %s", err)
			}
		}

		if config.Verbose {
			fmt.Printf("Added '%s', Role: '%s'\n", acct.Username, acct.Role)
		}
	} else {
		fmt.Printf("Dry-run: Add '%s', Role: '%s'\n", acct.Username, acct.Role)
	}

	return nil
}
