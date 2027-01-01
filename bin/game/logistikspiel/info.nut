class Logistikspiel extends GSInfo {
	function GetAuthor()      { return "Logistikspiel Deutschland"; }
	function GetName()        { return "Logistikspiel"; }
	function GetShortName()   { return "LGSP"; }
	function GetDescription() { return "Gut versorgte Städte wachsen schneller, Werke bieten Lieferverträge an."; }
	function GetVersion()     { return 1; }
	function MinVersionToLoad() { return 1; }
	function GetAPIVersion()  { return "17"; }
	function GetDate()        { return "2027-01-01"; }
	function CreateInstance() { return "Logistikspiel"; }
}

RegisterGS(Logistikspiel());
