#include "Combat/KeyBindings.h"
#include "Combat/Language.h"
#include "Misc/ConfigCacheIni.h"

namespace
{
	struct FBinding
	{
		const TCHAR* Id;
		const TCHAR* Label;
		FKey Default;
		FKey Key;
	};

	void Save(const FBinding& Binding)
	{
		GConfig->SetString(TEXT("Yamurath.Keys"), Binding.Id, *Binding.Key.ToString(), GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}

	TArray<FBinding>& GetAll()
	{
		static TArray<FBinding> All = []()
		{
			TArray<FBinding> List = {
				{ TEXT("Forward"), TEXT("Vpřed"), EKeys::W },
				{ TEXT("Back"), TEXT("Vzad"), EKeys::S },
				{ TEXT("Left"), TEXT("Vlevo"), EKeys::A },
				{ TEXT("Right"), TEXT("Vpravo"), EKeys::D },
				{ TEXT("Sprint"), TEXT("Sprint (držet)"), EKeys::LeftShift },
				{ TEXT("Jump"), TEXT("Skok"), EKeys::SpaceBar },
				{ TEXT("Attack"), TEXT("Útok (stačí držet)"), EKeys::LeftMouseButton },
				{ TEXT("Camera"), TEXT("Otáčet kamerou (držet)"), EKeys::RightMouseButton },
				{ TEXT("ZoomIn"), TEXT("Přiblížit kameru"), EKeys::MouseScrollUp },
				{ TEXT("ZoomOut"), TEXT("Oddálit kameru"), EKeys::MouseScrollDown },
				{ TEXT("Use"), TEXT("Mluvit, sebrat věci"), EKeys::E },
				{ TEXT("UseToo"), TEXT("Mluvit, sebrat (druhá klávesa)"), EKeys::Z },
				{ TEXT("Skill1"), TEXT("Aura meče"), EKeys::One },
				{ TEXT("Skill2"), TEXT("Točivý sek"), EKeys::Two },
				{ TEXT("Skill3"), TEXT("Výpad"), EKeys::Three },
				{ TEXT("Skill4"), TEXT("Úder do země"), EKeys::Four },
				{ TEXT("HealthPotion"), TEXT("Červený lektvar"), EKeys::Q },
				{ TEXT("ManaPotion"), TEXT("Modrý lektvar"), EKeys::R },
				{ TEXT("Inventory"), TEXT("Inventář"), EKeys::I },
				{ TEXT("Journal"), TEXT("Deník úkolů"), EKeys::J },
				{ TEXT("Map"), TEXT("Mapa"), EKeys::M },
				{ TEXT("Menu"), TEXT("Nastavení (vždy i Esc)"), EKeys::O } };
			check(List.Num() == static_cast<int32>(EGameKey::Count));

			for (FBinding& Binding : List)
			{
				FString Saved;
				GConfig->GetString(TEXT("Yamurath.Keys"), Binding.Id, Saved, GGameUserSettingsIni);
				const FKey Key(*Saved);
				Binding.Key = !Saved.IsEmpty() && Key.IsValid() ? Key : Binding.Default;
			}
			return List;
		}();
		return All;
	}

	FBinding& Find(EGameKey Action)
	{
		return GetAll()[static_cast<int32>(Action)];
	}
}

const TCHAR* KeyBindings::GetLabel(EGameKey Action)
{
	return Find(Action).Label;
}

FKey KeyBindings::Get(EGameKey Action)
{
	return Find(Action).Key;
}

void KeyBindings::Set(EGameKey Action, const FKey& Key)
{
	FBinding& Changed = Find(Action);
	for (FBinding& Other : GetAll())
	{
		if (&Other != &Changed && Other.Key == Key)
		{
			Other.Key = Changed.Key;
			Save(Other);
		}
	}
	Changed.Key = Key;
	Save(Changed);
}

void KeyBindings::Reset()
{
	for (FBinding& Binding : GetAll())
	{
		Binding.Key = Binding.Default;
		Save(Binding);
	}
}

FKey KeyBindings::Translate(const FKey& Pressed)
{
	const FBinding* Bound = GetAll().FindByPredicate([&Pressed](const FBinding& Binding) { return Binding.Key == Pressed; });
	if (Bound)
	{
		return Bound->Default;
	}
	const bool bMovedAway = GetAll().ContainsByPredicate([&Pressed](const FBinding& Binding) { return Binding.Default == Pressed; });
	return bMovedAway ? EKeys::Invalid : Pressed;
}

FString KeyBindings::GetName(EGameKey Action)
{
	const TPair<FKey, const TCHAR*> Names[] = {
		{ EKeys::LeftMouseButton, TEXT("Levé tlačítko") }, { EKeys::RightMouseButton, TEXT("Pravé tlačítko") }, { EKeys::MiddleMouseButton, TEXT("Prostřední tlačítko") },
		{ EKeys::MouseScrollUp, TEXT("Kolečko nahoru") }, { EKeys::MouseScrollDown, TEXT("Kolečko dolů") }, { EKeys::SpaceBar, TEXT("Mezerník") },
		{ EKeys::LeftShift, TEXT("Levý Shift") }, { EKeys::RightShift, TEXT("Pravý Shift") }, { EKeys::LeftControl, TEXT("Levý Ctrl") }, { EKeys::RightControl, TEXT("Pravý Ctrl") } };
	const FKey Key = Get(Action);
	for (const TPair<FKey, const TCHAR*>& Name : Names)
	{
		if (Name.Key == Key)
		{
			return Tr(Name.Value);
		}
	}
	return Key.GetDisplayName(false).ToString();
}
