package main

import (
	"fmt"
	"net/http"
	"os"
)

const dbtypeUsage string = `Where dbtype is one of the following options:
  sqlite                Use an internal SQLite database
  postgres              Use a PostgreSQL database

If the dbtype is postgres, a PostgreSQL connection string is required as an
additional argument. That connection string should be of the following form:
  postgresql://username:password@host[:port]/databaseName

No other command-specific arguments are available.

This command will create the database on the server if it does not already exist
and will initialize the database with the requisite tables for the SDTP server.
Usually this command will only be used when initially setting up the SDTP
server.

This command requires administrative privileges on the server.`

func setdbtypeHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s setDBType dbtype\n\n", os.Args[0])
	fmt.Printf("%s\n", dbtypeUsage)
	return nil
}

func setdbtypeCommand(ignored interface{}, args []string) error {
	connStr := ""

	if len(args) < 1 {
		return fmt.Errorf("This command requires a database type.")
	}

	if args[0] == "postgres" {
		if len(args) != 2 || args[1] == "" {
			return fmt.Errorf("Setting 'postgres' as database type requires a connection string")
		}

		connStr = args[1]

		if config.Dryrun || config.Verbose {
			fmt.Printf("Set database type to postgres with connection string '%s'\n", args[1])
		}
	} else if args[0] == "sqlite" {
		if len(args) != 1 {
			return fmt.Errorf("Setting 'sqlite' as database type requires no additional arguments")
		}

		if config.Dryrun || config.Verbose {
			fmt.Printf("Set database type to sqlite\n")
		}
	} else {
		return fmt.Errorf("Unknown database type: '%s'", args[0])
	}

	if !config.Dryrun {
		sdtp := SDTP()

		err, status := sdtp.SetDatabaseType(args[0], connStr)
		if err != nil {
			switch status {
				case http.StatusUnauthorized:
					return fmt.Errorf("Cannot set database type: Invalid or no credentials provided")

				case http.StatusForbidden:
					return fmt.Errorf("Cannot set database type: Admin credentials not provided")

				default:
					return fmt.Errorf("Cannot set database type: %s", err)
			}
		}
	}

	return nil
}
