package main

import (
	"fmt"
	"os"
	"strings"
)

var VERSION string = "untagged"
const COPYRIGHT string = `© 2020 United States Government as represented by the Administrator of the
National Aeronautics and Space Administration. No copyright is claimed in the
United States under Title 17, U.S.Code. All Other Rights Reserved.`

const USAGE string = `Where command is one of the following options:
  addAccount            Add a new account to the server
  addSubscription       Add a new subscription to an existing account
  createAccounts        Create accounts from a YAML file
  deleteAccount         Delete one or more accounts
  deleteSubscription    Delete one or more subscriptions from an account
  download              Download any new subscribed files from the server
  getConfig             Read server configuration
  help                  Print this help message
  listAccounts          List all accounts and subscriptions from the server
  listSubscriptions     List all subscriptions of a given account
  monitor               Monitor a directory and upload any new files to server
  put                   Upload file metadata from a YAML file
  setCACertificate      Perform initial CA certificate setup of server
  setConfig             Set server configuration parameters
  setDBType             Perform initial database setup of server
  setTLSCertificate     Perform initial TLS certificate setup of server
  upload                Upload one or more files to server

For more information on the above commands, use the --help flag with one of the
above commands.

Common Arguments:
  --base URL
    Set the base URL of the server.

  --cacert filename
    Set the CA certificate to verify certificates against.

  --cert filename
    Set your client certificate used for communication with the server.

  --config filename
    Use an alternate configuration file instead of $HOME/.sdtp.conf

  --dry-run
    Simulate the given command -- do not download or upload any files.

  --help
    Display help information for the given command.

  --key filename
    Set your private key file used with the certificate for server
	communication.

  --port number
    Set the port number that the server is listening on.

  --scheme urischeme
    Set the URI scheme used for server communication. Valid options are http
    or https.

  --server hostname
    Set the hostname of the server.

  --verbose
    Log verbose output from command.

Note that arguments given on the command line will override the defaults
specified in your configuration file.`

func version(interface{}, []string) error {
	fmt.Printf("sdtp Version %s\n", VERSION)
	fmt.Printf("Science Data Transfer Protocol Client\n\n")
	fmt.Printf("%s\n", COPYRIGHT)

	return nil
}

func usage(flags interface{}, args []string) error {
	version(flags, args)
	fmt.Printf("\n")
	fmt.Printf("Usage: %s command [flags] [arguments]\n\n", os.Args[0])
	fmt.Printf("%s\n", USAGE)

	return nil
}

type CommandFunc func(interface{}, []string) error

var commands = map[string]CommandFunc {
	"version":                  version,
	"copyright":                version,
	"usage":                    usage,
	"help":                     usage,
	"-h":                       usage,
	"--help":                   usage,
	"-help":                    usage,
	"-?":                       usage,
	"download":                 downloadCommand,
	"upload":                   uploadCommand,
	"put":                      putCommand,
	"monitor":                  monitorCommand,
	"addaccount":               addaccountCommand,
	"deleteaccount":            deleteaccountCommand,
	"createaccounts":           createaccountsCommand,
	"listaccounts":             listaccountsCommand,
	"addsubscription":          addsubscriptionCommand,
	"deletesubscription":       deletesubscriptionCommand,
	"listsubscriptions":        listsubscriptionsCommand,
	"getconfig":                getconfigCommand,
	"setconfig":                setconfigCommand,
	"settlscertificate":        settlscertificateCommand,
	"setcacertificate":         setcacertificateCommand,
	"setdbtype":                setdbtypeCommand,
}

var helpfuncs = map[string]CommandFunc {
	"download":                 downloadHelp,
	"upload":                   uploadHelp,
	"put":                      putHelp,
	"monitor":                  monitorHelp,
	"addaccount":               addaccountHelp,
	"deleteaccount":            deleteaccountHelp,
	"createaccounts":           createaccountsHelp,
	"listaccounts":             listaccountsHelp,
	"addsubscription":          addsubscriptionHelp,
	"deletesubscription":       deletesubscriptionHelp,
	"listsubscriptions":        listsubscriptionsHelp,
	"getconfig":                getconfigHelp,
	"setconfig":                setconfigHelp,
	"settlscertificate":        settlscertificateHelp,
	"setcacertificate":         setcacertificateHelp,
	"setdbtype":                setdbtypeHelp,
}

func main() {
	var cf CommandFunc
	var opts interface{} = nil
	parseConfig := true

	/* Figure out what the user is asking us to do. */
	if len(os.Args) < 2 {
		fmt.Fprintf(os.Stderr, "You must specify a command\n\n")
		fmt.Printf("Usage: %s command [flags] [arguments]\n", os.Args[0])
		fmt.Printf("%s\n", USAGE)
		os.Exit(1)
	}

	cmd := strings.ToLower(os.Args[1])

	fs, basicOpt := basicFlags(os.Args[0])
	cf, exists := commands[cmd]

	if !exists {
		fmt.Fprintf(os.Stderr, "Unknown command: '%s'\n\n", cmd)
		fmt.Printf("Usage: %s command [flags] [arguments]\n", os.Args[0])
		fmt.Printf("%s\n", USAGE)
		os.Exit(1)
	}

	switch cmd {
		case "version", "copyright":
			parseConfig = false

		case "usage", "help", "-h", "--help", "-help", "-?":
			parseConfig = false

		case "download":
			opts = downloadFlags(fs)

		case "upload":
			opts = uploadFlags(fs)

		case "monitor":
			opts = uploadFlags(fs)

		case "addaccount":
			opts = addAccountFlags(fs)

		case "setconfig":
			opts = setConfigFlags(fs)
	}

	/* Only parse the configuration if we've got a real operation to do. */
	if parseConfig {
		fs.Parse(os.Args[2:])

		if *basicOpt.Help {
			parseConfig = false
			cf, exists = helpfuncs[cmd]

			if !exists {
				fmt.Printf("No help is available for command '%s'.\n", cmd)
				os.Exit(1)
			}
		}

		err := ReadConfig(*basicOpt.Config, basicOpt)
		if err != nil {
			fmt.Fprintf(os.Stderr, "Error reading configuration: %s\n", err);
			os.Exit(1)
		}
	}

	err := cf(opts, fs.Args())
	if err != nil {
		fmt.Fprintf(os.Stderr, "%s\n", err)
		os.Exit(1)
	}

	os.Exit(0)
}
