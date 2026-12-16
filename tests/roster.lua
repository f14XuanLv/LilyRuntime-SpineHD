-- Only for a disposable, offline EL instance using a copied slot 0.
local dir = assert(os.getenv("EL_HD_RUN"))
local phase = assert(os.getenv("EL_HD_PHASE"))
local function emit(file, text)
    local stream = assert(io.open(dir.."/"..file, "a"))
    stream:write(text.."\n")
    stream:close()
end

local function valid(o) return o and o:IsValid() end
local system = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
local renderer = StaticFindObject("/Script/SpinePlugin.SpineSkeletonRendererComponent")
local levels = {1, 2, 5, 7, 9, 11}
local cases = {}
if phase == "special" then
    cases = {"p0001", "s5020"}
else
    if phase == "roster" then
        for i=1,6 do cases[#cases+1] = string.format("p%04d",i) end
    end
    for id in assert(os.getenv("EL_HD_IDS")):gmatch("%S+") do cases[#cases+1] = id end
end
local selected, pc, pawn, loader
local bindInput, playerInput
if phase == "special" then
    local runtime = assert(package.searchpath("LilyBridge",package.cpath))
    bindInput = assert(package.loadlib(runtime,"lj_bind_player_input"))
    playerInput = assert(package.loadlib(runtime,"lj_player_input"))
end
local frame, index = 0, 1
local seen = {}

local function load(path)
    local obj = StaticFindObject(path)
    if not valid(obj) then LoadAsset(path); obj = StaticFindObject(path) end
    assert(valid(obj), path)
    return obj
end

local function equip(id)
    local equipper = pc.SpiritEquipComponent
    local inventory = pc.InventoryComponent:GetItemSpiritInventory()
    local key = FName(id)
    if not inventory:HasItemByRowName(key) then
        pc.InventoryComponent:AddItem({DataTable=inventory:GetValidDataTable(),RowName=key})
    end
    equipper:SetCanChangeEquipment(true)
    equipper:UnequipAllSpirits()
    equipper:EquipSpiritToCurrentSet(key,3)
    pawn.MPComponent:Add(pawn.MPComponent:GetMaxMP())
    assert(equipper:IsSpiritEquipped(equipper:GetCurrentSummonSet(),key), id)
end

local function read(actor, role, id)
    local mesh = actor:GetComponentByClass(renderer)
    if not valid(mesh) then return end
    for slot=0,mesh:GetNumMaterials()-1 do
        local mat = mesh:GetMaterial(slot)
        if valid(mat) and mat:IsA(StaticFindObject("/Script/Engine.MaterialInstanceDynamic")) then
            local tex = mat:K2_GetTextureParameterValue(mesh.TextureParameterName)
            if valid(tex) then
                local path = tex:GetFullName():match(" (.+)$")
                local key = role.."|"..path
                if path:match("/Characters/([ps]%d+)_") == id and not seen[key] then
                    seen[key] = true
                    emit("bindings.tsv",table.concat({id,role,frame,slot,path,tex:Blueprint_GetSizeX(),
                        tex:Blueprint_GetSizeY(),mesh.TextureParameterName:ToString(),actor:GetClass():GetFName():ToString()},"\t"))
                end
            end
        end
    end
end

local function appearance(id)
    local i = tonumber(id:sub(2))
    if frame == 20 then
        local comp = pawn:GetComponentByClass(StaticFindObject("/Script/Zenith.ParameterPlayerComponent"))
        if not valid(comp) then comp = FindFirstOf("ParameterPlayerComponent") end
        comp:SetSkinLevel(levels[i])
    end
    if i == 6 and frame == 65 then
        local base = "/Game/_Zenith/Characters/p0006_Lily/p0006_Lily"
        pawn.SpineSkeletonAnimationEx:ReplaceSpineData(load(base..".p0006_Lily-atlas"),
            load(base..".p0006_Lily-data"),load(base.."-notify.p0006_Lily-notify"))
        emit("events.txt","ReplaceSpineData p0006")
    end
    if frame >= (i==6 and 70 or 40) then read(pawn,"player",id) end
end

local function companion(id)
    if frame < 5 then return end
    local refs = pc.SpiritCompanionComponent:GetOrderedCurrentCompanions()
    for i=1,3 do
        local entry = refs[i]
        local obj = entry and entry:get()
        if valid(obj) then
            local mesh = obj.SkeletonComponent
            if frame == 9 then
                local pos = pawn:K2_GetActorLocation()
                obj:SetMoveTargetWithTime(nil,{X=pos.X,Y=pos.Y+130,Z=pos.Z-pawn.CapsuleComponent:GetScaledCapsuleHalfHeight()
                    +obj.CapsuleComponent:GetScaledCapsuleHalfHeight()},.15,true,true)
                obj:SetIdleAnimationOverride("rest")
                obj.SpineAnimationComponent:PlayAnimation("rest",9,true,0,0,false)
            elseif frame == 22 then
                obj:SetActorHiddenInGame(false)
                mesh:SetHiddenInGame(false,true)
                mesh:SetVisibility(true,true)
                obj:OnShowSpine()
            elseif frame >= 26 then
                read(obj,"equipped-companion",id)
            end
        end
    end
end

local function summon(id)
    local input = pawn.ZenithInputComponent.NextInputSnapshot
    local offset = (frame-38)%95
    input.RawInputs = frame>=38 and offset<10 and 8 or 0
    input.CommandInputFlags = frame>=38 and offset==0 and 8 or 0
    if phase == "special" then
        if frame == 1 then
            local comp = pawn.ZenithInputComponent
            local prop = comp:Reflection():GetProperty("InputSnapshot")
            assert(bindInput(comp:GetAddress(),prop:ContainerPtrToValuePtr(comp,0)))
        end
        playerInput(0,input.RawInputs,input.CommandInputFlags,(offset<20 or frame<38) and 1 or 0)
        if frame == 37 then emit("events.txt","MP before "..pawn.MPComponent:GetCurrMP()) end
    end
    if frame < 37 then return end
    for _,sp in ipairs(FindAllOf("ZenithSpirit") or {}) do
        if valid(sp) and sp:IsActive() and valid(sp:GetSummoner()) and sp:GetSummoner():GetAddress()==pawn:GetAddress() then
            read(sp,"active-summon",id)
        end
    end
    if phase == "special" then
        local command = pawn.CommandQueueComponent:GetCurrentCommand()
        if valid(command) and valid(command.CommandAction) then
            local key = command.CommandAction:GetClass():GetFullName()
            if not seen[key] then
                seen[key] = true
                emit("events.txt",key.." MP "..pawn.MPComponent:GetCurrMP())
            end
        end
        for _,a in ipairs(FindAllOf("AbilityHitbox_s5021_attack_SP_Lv1_C") or {}) do
            if valid(a) and a:IsLaunched() and valid(a:GetWorld()) and a:GetWorld():GetAddress()==pawn:GetWorld():GetAddress() then
                local src = a:GetInvoker()
                local owned = valid(src) and src:GetAddress()==pawn:GetAddress()
                if valid(src) and src:IsA(StaticFindObject("/Script/Zenith.ZenithSpirit")) then
                    owned = valid(src:GetSummoner()) and src:GetSummoner():GetAddress()==pawn:GetAddress()
                end
                if owned then
                    read(a,"launched-ability","s5021")
                    if not seen.sp then
                        emit("events.txt","MP after "..pawn.MPComponent:GetCurrMP())
                        seen.sp = true
                    end
                end
            end
        end
    end
end

local function update()
    if not valid(pawn) then
        pc = FindFirstOf("ZenithPlayerController")
        loader = FindFirstOf("WorldLoaderSubsystem")
        if not selected then
            local title = FindFirstOf("TitleMap_C")
            local save = FindFirstOf("SaveSubsystem")
            if valid(title) and valid(title.TitleMenu) and valid(save) and save:IsSettingsLoaded()
                and save:HasSaveDataInSlotIndex(0) then
                title:OnSaveSlotSelected(0,2)
                selected = true
            end
        elseif valid(pc) and valid(pc.Pawn) and valid(loader) and loader:IsGameMapReady(true) and not loader:IsLoading(true) then
            pawn = pc.Pawn
            emit("events.txt",loader:GetCurrentGameMapID():ToString())
        end
        return
    end
    local id = cases[index]
    if not id then
        emit("done","completed "..#cases)
        system:ExecuteConsoleCommand(pawn,"quit",pc)
        return true
    end
    frame = frame+1
    local player = id:sub(1,1)=="p"
    if frame==1 then
        emit("events.txt",id)
        if not player then equip(id) end
    end
    if player then appearance(id)
    elseif phase=="companion" then companion(id)
    else summon(id) end
    if frame >= (player and 108 or (phase=="companion" and 62 or 165)) then
        index=index+1
        frame=0
    end
end
LoopInGameThreadAfterFrames(0,function()
    local ok,done = pcall(update)
    if not ok then emit("error.txt",tostring(done));return true end
    return done==true
end)
