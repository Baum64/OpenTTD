class Liefervertraege extends GSInfo {
	function GetAuthor()      { return "Logistikspiel Deutschland"; }
	function GetName()        { return "Liefervertraege"; }
	function GetShortName()   { return "LVTR"; }
	function GetDescription() { return "Werke bieten Lieferverträge mit Prämien an. Strafen gibt es nicht."; }
	function GetVersion()     { return 1; }
	function MinVersionToLoad() { return 1; }
	function GetAPIVersion()  { return "17"; }
	function GetDate()        { return "2027-01-01"; }
	function CreateInstance() { return "Liefervertraege"; }
}

RegisterGS(Liefervertraege());
