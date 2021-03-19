package main

import (
	"fmt"
	"net/http"
	"os"
	"strings"
)

const addsubscriptionUsage string = `Where username is a single account username and each tag=value pair is a
particular file tag to monitor in the subscription.

A file will be considered to match the subscription if and only if it has all of
the specified tags set in its metadata.

No other command-specific arguments are available.

This command will add a subscription to the given user on the SDTP server,
allowing this user to download the files tagged with the given tags.

This command requires administrative privileges on the server.`

func addsubscriptionHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s addSubscription username tag=value [tag=value ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", addsubscriptionUsage)
	return nil
}

func addsubscriptionCommand(ignored interface{}, args []string) error {
	if len(args) < 2 {
		return fmt.Errorf("Adding a subscription requires at least a username and one tag=value pair.")
	}

	username := args[0]
	tags := make(map[string]interface{})
	for _, tag := range args[1:] {
		parts := strings.Split(tag, "=")
		if len(parts) != 2 {
			return fmt.Errorf("Cannot add subscription: Tag must be 'key=value': ", tag)
		}
		tags[parts[0]] = parts[1]
	}

	sdtp := SDTP()

	if !config.Dryrun {
		err, status := sdtp.PutSubscription(username, tags)
		if err != nil {
			switch status {
				case http.StatusUnauthorized:
					return fmt.Errorf("Cannot add subscription: Invalid or no credentials provided")

				case http.StatusForbidden:
					return fmt.Errorf("Cannot add subscription: Admin credentials not provided")

				default:
					return fmt.Errorf("Cannot add subscription: %s", err)
			}
		}

		if config.Verbose {
			fmt.Printf("Added subscription to User '%s', For: '%s'\n", username, tags)
		}
	} else {
		fmt.Printf("Dry-run: Add Subscription to User '%s', For: '%s'\n", username, tags)
	}

	return nil
}
